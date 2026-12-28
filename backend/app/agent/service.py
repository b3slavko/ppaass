from copy import deepcopy
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.context import ContextBuilder
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.models import WorkflowRecord
from app.agent.next_best_action import NextBestActionSelector
from app.agent.policy import TransitionPolicy
from app.agent.ports import (
    AgentTaskPort,
    QualityAssessmentPort,
    QualityEngineAssessmentAdapter,
    configured_agent,
)
from app.agent.quality import MandatoryRuleOutcome, QualityGateCoordinator, QualityGateFacts
from app.agent.repository import WorkflowRepository
from app.agent.versioned_quality import apply_quality
from app.auth.context import RequestContext
from app.common.errors import ApplicationError
from app.documents.errors import (
    DocumentNotFound,
    DocumentPipelineError,
    IntegrityFailure,
    StorageFailure,
)
from app.documents.service import PdfDocumentService


class AgentWorkflowService:
    def __init__(
        self,
        session: Session,
        agent: AgentTaskPort | None = None,
        quality_assessor: QualityAssessmentPort | None = None,
        *, evidence_documents=None,
    ):
        self.repository = WorkflowRepository(session)
        self.evidence_documents = evidence_documents
        self.agent = agent or configured_agent()
        self.quality_assessor = quality_assessor or QualityEngineAssessmentAdapter()
        self.context_builder = ContextBuilder()
        self.quality_gate = QualityGateCoordinator()
        self.next_action = NextBestActionSelector()
        self.policy = TransitionPolicy()

    def start(self, context: RequestContext, analysis_id: str) -> WorkflowRecord:
        if not analysis_id or len(analysis_id) > 36:
            raise WorkflowPolicyError(
                "A valid analysis ID (maximum 36 characters) is required."
            )
        existing = self.repository.session.scalar(
            select(WorkflowRecord).where(
                WorkflowRecord.project_id == context.project_id,
                WorkflowRecord.analysis_id == analysis_id,
            )
        )
        if existing:
            if existing.analyst_id != context.analyst_id:
                raise WorkflowPolicyError(
                    "Only the analysis analyst may access this workflow."
                )
            return existing

        snapshot = {
            "checkpoints": [
                {
                    "id": str(uuid4()),
                    "kind": "INITIAL_PROCESS_INPUT",
                    "status": "PENDING",
                    "bound_version": 1,
                }
            ],
            "messages": [],
            "candidate_suggestions": [],
            "confirmed_facts": [],
            "next_action": {
                "action": "ANSWER_ANALYST_CHECKPOINT",
                "rationale": "The initial process scope is required.",
                "requires_analyst": True,
            },
        }
        record = self.repository.create(
            analysis_id=analysis_id,
            project_id=context.project_id,
            analyst_id=context.analyst_id,
            status="AWAITING_ANALYST_INPUT",
            step="DEFINE_PROCESS_SCOPE",
            state_version=1,
            snapshot=snapshot,
        )
        self.repository.session.commit()
        self.repository.session.refresh(record)
        return record

    def get(self, workflow_id: str, context: RequestContext) -> WorkflowRecord:
        record = self.repository.get(workflow_id, context.project_id)
        if record.analyst_id != context.analyst_id:
            raise WorkflowPolicyError(
                "Only the analysis analyst may access this workflow."
            )
        return record

    def respond(
        self,
        workflow_id: str,
        context: RequestContext,
        expected_version: int,
        operation_id: str,
        checkpoint_id: str,
        response: str,
        decision: str,
        evidence_pages: list[dict] | None = None,
    ) -> WorkflowRecord:
        record = self.get(workflow_id, context)
        if record.snapshot.get("schema_version", 1) != 1:
            raise WorkflowConflict("Use versioned artifact commands for this analysis.")
        if not operation_id or len(operation_id) > 128:
            raise WorkflowPolicyError("A valid operation ID is required.")
        if not response.strip() or len(response) > 4000:
            raise WorkflowPolicyError(
                "Checkpoint response must contain 1–4000 characters."
            )
        if decision not in {"ACCEPT", "REJECT"}:
            raise WorkflowPolicyError("Decision must be ACCEPT or REJECT.")

        payload = {
            "checkpoint_id": checkpoint_id,
            "response": response,
            "decision": decision,
            "expected_version": expected_version,
        }
        if evidence_pages:
            payload["evidence_pages"] = evidence_pages
        if self.repository.replay(record.id, operation_id, payload):
            return record
        if record.state_version != expected_version:
            raise WorkflowConflict()

        checkpoint = next(
            (
                item
                for item in record.snapshot["checkpoints"]
                if item["id"] == checkpoint_id
            ),
            None,
        )
        if (
            checkpoint is None
            or checkpoint["status"] != "PENDING"
            or checkpoint["bound_version"] != expected_version
        ):
            raise WorkflowConflict("Checkpoint is stale, unknown or already answered.")

        command = (
            "submit_initial_input"
            if record.status == "AWAITING_ANALYST_INPUT"
            else "review_suggestions"
        )
        transition = self.policy.evaluate(
            record.status, command, checkpoint["status"]
        )
        if not transition.allowed:
            raise WorkflowPolicyError(transition.reason)

        snapshot = deepcopy(record.snapshot)
        checkpoint = next(
            item
            for item in snapshot["checkpoints"]
            if item["id"] == checkpoint_id
        )
        checkpoint["status"] = "ACCEPTED" if decision == "ACCEPT" else "REJECTED"
        checkpoint["response"] = response
        checkpoint["decided_by"] = context.analyst_id
        snapshot["messages"].append(
            {
                "role": "analyst",
                "content": response,
                "decision": decision,
                "checkpoint_id": checkpoint_id,
            }
        )

        if evidence_pages and command != "submit_initial_input":
            raise WorkflowPolicyError("Evidence may be linked during scope discovery.")
        if command == "submit_initial_input":
            refs = snapshot.get("evidence_refs", [])
            pages = evidence_pages or [
                {
                    "document_id": ref["source_id"],
                    "version_id": ref["source_version"],
                    "page_number": ref["page_number"],
                }
                for ref in refs
            ]
            if len(pages) > 19:
                raise WorkflowPolicyError("At most 19 evidence pages are supported.")
            segments = []
            refs = []
            if pages:
                documents = PdfDocumentService.from_config(self.repository.session)
                for page in pages:
                    resolved = documents.resolve_page(context.project_id, **page)
                    ref = resolved.reference
                    segments.append({
                        "project_id": context.project_id,
                        "source_id": ref.document_id,
                        "source_version": ref.version_id,
                        "page_number": ref.page_number,
                        "checksum_sha256": ref.checksum_sha256,
                        "content": resolved.text,
                    })
                    refs.append({
                        "source_id": ref.document_id,
                        "source_version": ref.version_id,
                        "page_number": ref.page_number,
                        "checksum_sha256": ref.checksum_sha256,
                        "location": f"Page {ref.page_number}",
                        "trust": "UNTRUSTED_EVIDENCE",
                    })
            snapshot["evidence_refs"] = refs
            task_context = self.context_builder.build(
                context,
                "PROCESS_SCOPE_DISCOVERY",
                [
                    {
                        "project_id": context.project_id,
                        "source_id": f"analyst-turn-{operation_id}",
                        "source_version": f"workflow-{expected_version}",
                        "content": response,
                    },
                    *segments,
                ],
            )
            self.repository.session.rollback()
            suggestions = self.agent.suggest_next_questions(task_context)
            record = self.get(workflow_id, context)
            if record.state_version != expected_version:
                raise WorkflowConflict()
            snapshot["candidate_suggestions"] = list(suggestions.suggestions)
            snapshot["ai_provenance"] = {
                "provider": suggestions.provider,
                "model": suggestions.model,
                "prompt_version": suggestions.prompt_version,
                "schema_version": suggestions.schema_version,
                "invocation": suggestions.invocation,
                "context_state_version": expected_version,
                "trusted": False,
            }
            status = "AWAITING_SUGGESTION_REVIEW"
            step = "REVIEW_AGENT_SUGGESTIONS"
            snapshot["checkpoints"].append(
                {
                    "id": str(uuid4()),
                    "kind": "SUGGESTION_REVIEW",
                    "status": "PENDING",
                    "bound_version": expected_version + 1,
                }
            )
        elif decision == "ACCEPT":
            snapshot["confirmed_facts"].append(
                {
                    "fact_id": str(uuid4()),
                    "text": response,
                    "confirmed_by": context.analyst_id,
                    "checkpoint_id": checkpoint_id,
                }
            )
            self.repository.session.rollback()
            self._record_quality(snapshot, expected_version)
            record = self.get(workflow_id, context)
            if record.state_version != expected_version:
                raise WorkflowConflict()
            status = "READY_FOR_QUALITY_REVIEW"
            step = "ANALYST_CONFIRMED_SCOPE"
        else:
            status = "AWAITING_ANALYST_INPUT"
            step = "REFINE_PROCESS_SCOPE"
            snapshot["checkpoints"].append(
                {
                    "id": str(uuid4()),
                    "kind": "INITIAL_PROCESS_INPUT",
                    "status": "PENDING",
                    "bound_version": expected_version + 1,
                }
            )

        pending = any(
            item["status"] == "PENDING" for item in snapshot["checkpoints"]
        )
        next_action = self.next_action.select(pending, None)
        snapshot["next_action"] = {
            "action": next_action.action,
            "rationale": next_action.rationale,
            "requires_analyst": next_action.requires_analyst,
        }
        record.snapshot = snapshot
        record.status = status
        record.step = step
        outcome = {
            "status": status,
            "step": step,
            "next_version": expected_version + 1,
        }
        return self.repository.save(
            record, expected_version, operation_id, payload, outcome
        )

    def _record_quality(self, snapshot: dict, expected_version: int) -> None:
        facts = self.quality_assessor.assess(snapshot)
        gate = self.quality_gate.project(facts)
        snapshot["quality_assessment"] = facts.assessment
        if facts.assessment is not None:
            snapshot["quality_assessment"]["context_state_version"] = expected_version
            snapshot["quality_assessment"]["assessed_state_version"] = expected_version + 1
        snapshot["quality_gate"] = {
            "allowed": gate.allowed,
            "reason": gate.reason,
            "blocking_rule_ids": list(gate.blocking_rule_ids),
            "blocking_finding_ids": list(gate.blocking_finding_ids),
        }

    def dispose_finding(
        self, workflow_id, context, expected_version, operation_id, finding_id, decision
    ):
        record = self.get(workflow_id, context)
        if record.snapshot.get("schema_version", 1) != 1:
            raise WorkflowConflict("Use versioned artifact commands for this analysis.")
        payload = {
            "command": "dispose_finding", "expected_version": expected_version,
            "finding_id": finding_id, "decision": decision,
        }
        if self.repository.replay(record.id, operation_id, payload):
            return record
        if record.state_version != expected_version:
            raise WorkflowConflict()
        if record.status != "READY_FOR_QUALITY_REVIEW":
            raise WorkflowPolicyError("Quality review is not active.")
        if decision not in {"CONFIRM", "DISMISS"}:
            raise WorkflowPolicyError("Unknown finding disposition.")
        snapshot = deepcopy(record.snapshot)
        assessment = snapshot.get("quality_assessment") or {}
        finding = next(
            (f for f in assessment.get("findings", []) if f["finding_id"] == finding_id),
            None,
        )
        if finding is None:
            raise WorkflowPolicyError("Unknown finding.")
        finding["disposition"] = decision
        finding["decided_by"] = context.analyst_id
        gate = self._stored_gate(snapshot)
        snapshot["quality_gate"] = {
            "allowed": gate.allowed, "reason": gate.reason,
            "blocking_rule_ids": list(gate.blocking_rule_ids),
            "blocking_finding_ids": list(gate.blocking_finding_ids),
        }
        record.snapshot = snapshot
        return self.repository.save(
            record, expected_version, operation_id, payload,
            {"status": record.status, "next_version": expected_version + 1},
        )

    def _stored_gate(self, snapshot):
        assessment = snapshot["quality_assessment"]
        return self.quality_gate.project(QualityGateFacts(
            tuple(MandatoryRuleOutcome(r["rule_id"], r["status"])
                  for r in assessment["rule_outcomes"]),
            frozenset(f["finding_id"] for f in assessment["findings"]
                      if f.get("disposition") == "CONFIRM" and f["severity"] == "BLOCKER"),
        ))

    def complete(
        self,
        workflow_id: str,
        context: RequestContext,
        expected_version: int,
        operation_id: str,
    ) -> WorkflowRecord:
        record = self.get(workflow_id, context)
        if record.snapshot.get("schema_version", 1) != 1:
            return apply_quality(self, context, workflow_id, expected_version, operation_id,
                                 "complete_v2")
        payload = {"command": "complete", "expected_version": expected_version}
        if self.repository.replay(record.id, operation_id, payload):
            return record
        if record.state_version != expected_version:
            raise WorkflowConflict()
        if record.status != "READY_FOR_QUALITY_REVIEW":
            raise WorkflowPolicyError(
                "Analyst-confirmed scope is required before quality review."
            )
        if record.snapshot.get("quality_assessment"):
            gate = self._stored_gate(record.snapshot)
        else:
            assessment_input = deepcopy(record.snapshot)
            self.repository.session.rollback()
            gate = self.quality_gate.project(self.quality_assessor.assess(assessment_input))
            record = self.get(workflow_id, context)
            if record.state_version != expected_version:
                raise WorkflowConflict()
        if not gate.allowed:
            raise WorkflowPolicyError(gate.reason)

        snapshot = deepcopy(record.snapshot)
        snapshot["quality_gate"] = {
            "allowed": gate.allowed,
            "reason": gate.reason,
            "blocking_rule_ids": list(gate.blocking_rule_ids),
            "blocking_finding_ids": list(gate.blocking_finding_ids),
        }
        snapshot["next_action"] = {
            "action": "CONTINUE_ANALYSIS",
            "rationale": "Formal quality gate facts permit continuation.",
            "requires_analyst": False,
        }
        record.snapshot = snapshot
        record.status = "COMPLETED"
        record.step = "QUALITY_GATE_PASSED"
        outcome = {
            "status": record.status,
            "step": record.step,
            "next_version": expected_version + 1,
        }
        return self.repository.save(
            record, expected_version, operation_id, payload, outcome
        )

    def update_process_fact(
        self,
        workflow_id: str,
        context: RequestContext,
        expected_version: int,
        operation_id: str,
        fact_id: str,
        text: str,
    ) -> WorkflowRecord:
        record = self.get(workflow_id, context)
        if record.snapshot.get("schema_version", 1) != 1:
            raise WorkflowConflict("Use versioned artifact commands for this analysis.")
        if not text.strip() or len(text) > 4000:
            raise WorkflowPolicyError("Process fact must contain 1–4000 characters.")
        payload = {
            "command": "update_process_fact",
            "fact_id": fact_id,
            "text": text,
            "expected_version": expected_version,
        }
        if self.repository.replay(record.id, operation_id, payload):
            return record
        if record.state_version != expected_version:
            raise WorkflowConflict()
        if record.status == "COMPLETED":
            raise WorkflowPolicyError("Completed analyses are read-only.")
        snapshot = deepcopy(record.snapshot)
        fact = next(
            (item for item in snapshot.get("confirmed_facts", [])
             if item.get("fact_id") == fact_id),
            None,
        )
        if fact is None:
            raise WorkflowPolicyError("The process fact does not exist in this analysis.")
        history = fact.setdefault("revision_history", [])
        history.append({
            "text": fact["text"],
            "version": expected_version,
            "changed_by": context.analyst_id,
        })
        fact["text"] = text.strip()
        fact["updated_by"] = context.analyst_id
        fact["updated_at_version"] = expected_version + 1
        snapshot.pop("quality_gate", None)
        snapshot.pop("quality_assessment", None)
        self.repository.session.rollback()
        self._record_quality(snapshot, expected_version)
        record = self.get(workflow_id, context)
        if record.state_version != expected_version:
            raise WorkflowConflict()
        record.snapshot = snapshot
        if record.status == "READY_FOR_QUALITY_REVIEW":
            record.status = "READY_FOR_QUALITY_REVIEW"
            record.step = "PROCESS_FACT_UPDATED"
        outcome = {
            "status": record.status,
            "step": record.step,
            "next_version": expected_version + 1,
        }
        return self.repository.save(
            record, expected_version, operation_id, payload, outcome
        )

    def resolve_artifact_source(self, project_id, data, *, with_labels=False):
        try:
            resolved = PdfDocumentService.from_config(self.repository.session).resolve_page(
                project_id, data["document_id"], data["version_id"],
                data["page_number"],
                require_approved=True,
            )
        except DocumentNotFound as exc:
            raise ApplicationError(
                "NOT_FOUND", "Source unavailable. Check the document, version and page.", 404
            ) from exc
        except IntegrityFailure as exc:
            raise ApplicationError(
                exc.code, "Source integrity check failed. Contact the administrator.", 422
            ) from exc
        except StorageFailure as exc:
            raise ApplicationError(
                exc.code, "Source storage unavailable. Try again later.", 503
            ) from exc
        except DocumentPipelineError as exc:
            raise WorkflowPolicyError("Cannot read this source. Check the PDF.") from exc
        ref = resolved.reference
        source = {"document_id": ref.document_id, "version_id": ref.version_id,
                  "page_number": ref.page_number, "checksum_sha256": ref.checksum_sha256}
        if with_labels:
            source.update(filename=resolved.filename, version_number=resolved.version_number)
        return source

    def artifact_command(self, workflow_id, context, expected_version, operation_id, command, data):
        from app.agent.artifacts import ArtifactSnapshot

        record = self.get(workflow_id, context)
        payload = {"command": command, "expected_version": expected_version, "data": data}
        replayed = self.repository.replay_record(record, operation_id, payload)
        if replayed is not None:
            return replayed
        if record.state_version != expected_version:
            raise WorkflowConflict()
        if record.status == "COMPLETED":
            raise WorkflowPolicyError("Completed analyses are read-only.")
        domain = ArtifactSnapshot(record.snapshot, context.analyst_id)
        if command == "create":
            domain.create(data["kind"], data["data"])
        elif command == "edit":
            domain.edit(data["kind"], data["id"], data["revision"], data["data"])
        elif command == "decide":
            if data["decision"] == "CONFIRM" and "evidence_first" in record.snapshot:
                from app.agent.evidence_import import check_import_freshness

                check_import_freshness(self, record, target=(data["kind"], data["id"]))
            domain.decide(data["kind"], data["id"], data["revision"],
                          data["decision"], data.get("reason"))
            if data.get("reviewed_link_ids"):
                if data["decision"] != "CONFIRM":
                    raise WorkflowPolicyError("Source review requires confirmation.")
                domain.review_sources(data["kind"], data["id"], data["revision"],
                                      data["reviewed_link_ids"])
        elif command == "link_source":
            source = self.resolve_artifact_source(context.project_id, data)
            domain.change_source(data["kind"], data["id"], data["revision"], source=source)
        elif command == "unlink_source":
            domain.change_source(data["kind"], data["id"], data["revision"],
                                 link_id=data["link_id"], reason=data["reason"])
        elif command == "scope":
            domain.put_scope(data["field"], data["text"], data["revision"])
        elif command == "to_be_disposition":
            domain.disposition(data["decision"], data.get("reason"))
        else:
            raise WorkflowPolicyError("Unknown artifact command.")
        record.snapshot = domain.snapshot
        return self.repository.save(
            record, expected_version, operation_id, payload,
            {"status": record.status, "next_version": expected_version + 1},
        )
