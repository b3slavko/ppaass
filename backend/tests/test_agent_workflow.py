import pytest
from app.agent.errors import WorkflowConflict, WorkflowNotFound, WorkflowPolicyError
from app.agent.models import WorkflowRecord
from app.agent.ports import FakeAgentTaskAdapter
from app.agent.quality import MandatoryRuleOutcome, QualityGateFacts
from app.agent.service import AgentWorkflowService
from app.agent.tools import ToolDescriptor, ToolPolicyGuard, ToolRegistry
from app.auth.context import RequestContext
from app.documents.models import DocumentBase
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


class PassingQualityAssessmentAdapter:
    def assess(self, workflow_snapshot: dict) -> QualityGateFacts:
        del workflow_snapshot
        return QualityGateFacts((MandatoryRuleOutcome("RULE-1", "PASS"),))


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    DocumentBase.metadata.create_all(engine)
    with Session(engine) as db:
        yield db


@pytest.fixture
def context():
    return RequestContext("analyst-1", "project-1", "correlation-1")


def pending_checkpoint(record):
    return next(
        item
        for item in record.snapshot["checkpoints"]
        if item["status"] == "PENDING"
    )


def reach_quality_review(service, context, analysis_id):
    record = service.start(context, analysis_id)
    first = pending_checkpoint(record)
    record = service.respond(
        record.id, context, 1, "op-1", first["id"], "Process scope", "ACCEPT"
    )
    second = pending_checkpoint(record)
    return service.respond(
        record.id, context, 2, "op-2", second["id"], "Scope is correct", "ACCEPT"
    )


def test_bounded_workflow_requires_analyst_review_before_confirmation(
    session, context
):
    service = AgentWorkflowService(session)
    record = service.start(context, "analysis-1")
    assert record.status == "AWAITING_ANALYST_INPUT"
    first = pending_checkpoint(record)
    record = service.respond(
        record.id, context, 1, "op-1", first["id"], "Process scope", "ACCEPT"
    )
    assert record.status == "AWAITING_SUGGESTION_REVIEW"
    assert record.snapshot["candidate_suggestions"]
    assert record.snapshot["ai_provenance"]["trusted"] is False
    assert record.snapshot["confirmed_facts"] == []
    assert record.snapshot["next_action"]["requires_analyst"] is True

    second = pending_checkpoint(record)
    record = service.respond(
        record.id, context, 2, "op-2", second["id"], "Scope is correct", "ACCEPT"
    )
    assert record.status == "READY_FOR_QUALITY_REVIEW"
    assert record.snapshot["confirmed_facts"][0]["confirmed_by"] == "analyst-1"


def test_stale_concurrent_response_is_rejected(session, context):
    service = AgentWorkflowService(session)
    record = service.start(context, "analysis-2")
    checkpoint = pending_checkpoint(record)
    service.respond(
        record.id, context, 1, "op-1", checkpoint["id"], "Scope", "ACCEPT"
    )
    with pytest.raises(WorkflowConflict):
        service.respond(
            record.id, context, 1, "op-2", checkpoint["id"], "Stale", "ACCEPT"
        )


def test_operation_idempotency_and_payload_conflict(session, context):
    service = AgentWorkflowService(session)
    record = service.start(context, "analysis-3")
    checkpoint = pending_checkpoint(record)
    accepted = service.respond(
        record.id, context, 1, "op-1", checkpoint["id"], "Scope", "ACCEPT"
    )
    replayed = service.respond(
        record.id, context, 1, "op-1", checkpoint["id"], "Scope", "ACCEPT"
    )
    assert replayed.state_version == accepted.state_version
    with pytest.raises(WorkflowConflict):
        service.respond(
            record.id,
            context,
            1,
            "op-1",
            checkpoint["id"],
            "Different input",
            "ACCEPT",
        )


def test_optimistic_version_guard_rejects_a_second_concurrent_writer(tmp_path, context):
    database = tmp_path / "workflow.db"
    engine = create_engine(f"sqlite:///{database}")
    DocumentBase.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as first_session, Session(
        engine, expire_on_commit=False
    ) as second_session:
        first_service = AgentWorkflowService(first_session)
        second_service = AgentWorkflowService(second_session)
        record = first_service.start(context, "analysis-concurrent")
        first_snapshot = second_service.get(record.id, context)
        second_session.commit()
        checkpoint_id = pending_checkpoint(record)["id"]
        first_service.respond(
            record.id, context, 1, "writer-1", checkpoint_id, "First writer", "ACCEPT"
        )
        assert first_snapshot.state_version == 1
        with pytest.raises(WorkflowConflict):
            second_service.respond(
                first_snapshot.id,
                context,
                1,
                "writer-2",
                checkpoint_id,
                "Stale second writer",
                "ACCEPT",
            )


def test_project_and_analyst_scope_are_enforced(session, context):
    service = AgentWorkflowService(session)
    record = service.start(context, "analysis-4")
    with pytest.raises(WorkflowNotFound):
        service.get(record.id, RequestContext("analyst-1", "project-2", "c"))
    with pytest.raises(WorkflowPolicyError):
        service.respond(
            record.id,
            RequestContext("other", "project-1", "c"),
            1,
            "op",
            pending_checkpoint(record)["id"],
            "Scope",
            "ACCEPT",
        )


def test_tool_registry_is_allowlisted_and_checkpoint_guarded(context):
    registry = ToolRegistry(ToolPolicyGuard())
    registry.register(
        ToolDescriptor("record-observation", "v1", True, True),
        lambda args: {"recorded": args["text"]},
    )
    with pytest.raises(WorkflowPolicyError):
        registry.execute("unknown", {}, context, "project-1")
    with pytest.raises(WorkflowPolicyError):
        registry.execute("record-observation", {"text": "x"}, context, "project-1")
    with pytest.raises(WorkflowPolicyError):
        registry.execute(
            "record-observation", {"text": "x"}, context, "project-2", True
        )
    assert registry.execute(
        "record-observation", {"text": "x"}, context, "project-1", True
    ) == {"recorded": "x"}


def test_quality_gate_uses_connected_engine_and_fails_closed_without_structured_evidence(
    session, context
):
    service = AgentWorkflowService(session)
    record = reach_quality_review(service, context, "analysis-5")
    with pytest.raises(WorkflowPolicyError, match="INSUFFICIENT_EVIDENCE"):
        service.complete(record.id, context, record.state_version, "complete-1")
    assert service.get(record.id, context).status == "READY_FOR_QUALITY_REVIEW"


def test_quality_gate_allows_completion_only_after_formal_pass(session, context):
    service = AgentWorkflowService(
        session, FakeAgentTaskAdapter(), PassingQualityAssessmentAdapter()
    )
    record = reach_quality_review(service, context, "analysis-6")
    completed = service.complete(
        record.id, context, record.state_version, "complete-1"
    )
    assert completed.status == "COMPLETED"
    assert completed.snapshot["quality_gate"]["allowed"] is True
    replayed = service.complete(
        record.id, context, record.state_version - 1, "complete-1"
    )
    assert replayed.state_version == completed.state_version


def test_excluded_runtime_capabilities_are_not_persisted():
    assert not hasattr(WorkflowRecord, "project_memory")
    assert not hasattr(WorkflowRecord, "job_id")


def test_process_fact_update_is_versioned_idempotent_and_preserves_history(
    session, context
):
    service = AgentWorkflowService(session)
    record = reach_quality_review(service, context, "analysis-fact-edit")
    fact = record.snapshot["confirmed_facts"][0]
    original_version = record.state_version
    updated = service.update_process_fact(
        record.id, context, original_version, "fact-edit-1",
        fact["fact_id"], "Updated confirmed process scope",
    )
    assert updated.state_version == original_version + 1
    assert (
        updated.snapshot["confirmed_facts"][0]["text"]
        == "Updated confirmed process scope"
    )
    assert (
        updated.snapshot["confirmed_facts"][0]["revision_history"][0]["text"]
        == "Scope is correct"
    )
    replayed = service.update_process_fact(
        record.id, context, original_version, "fact-edit-1",
        fact["fact_id"], "Updated confirmed process scope",
    )
    assert replayed.state_version == updated.state_version


def test_process_fact_update_rejects_stale_version_and_unknown_fact(session, context):
    service = AgentWorkflowService(session)
    record = reach_quality_review(service, context, "analysis-fact-stale")
    fact = record.snapshot["confirmed_facts"][0]
    original_version = record.state_version
    service.update_process_fact(
        record.id, context, original_version, "fact-edit-2",
        fact["fact_id"], "First update",
    )
    with pytest.raises(WorkflowConflict):
        service.update_process_fact(
            record.id, context, original_version, "fact-edit-3",
            fact["fact_id"], "Stale update",
        )
    with pytest.raises(WorkflowPolicyError):
        service.update_process_fact(
            record.id, context, original_version + 1, "fact-edit-4",
            "missing", "Unknown fact",
        )


def test_pdf_page_provenance_survives_workflow_reload(session, context, monkeypatch):
    from app.documents.service import EvidenceReference, PdfDocumentService, ResolvedEvidence

    class Documents:
        def resolve_page(self, project_id, document_id, version_id, page_number):
            assert project_id == context.project_id
            return ResolvedEvidence(
                EvidenceReference(document_id, version_id, "a" * 64, page_number, "PDF text"),
                "PDF text",
            )

    class CapturingAgent(FakeAgentTaskAdapter):
        def suggest_next_questions(self, task_context):
            segment = task_context.segments[1]
            assert segment.page_number == 2
            assert segment.source_version == "v1"
            assert segment.content == "PDF text"
            return super().suggest_next_questions(task_context)

    monkeypatch.setattr(PdfDocumentService, "from_config", lambda session: Documents())
    service = AgentWorkflowService(session, CapturingAgent())
    record = service.start(context, "analysis-evidence")
    record = service.respond(
        record.id, context, 1, "evidence-op", pending_checkpoint(record)["id"],
        "Scope", "ACCEPT", [{"document_id": "doc", "version_id": "v1", "page_number": 2}],
    )
    workflow_id = record.id
    session.expire_all()
    ref = service.get(workflow_id, context).snapshot["evidence_refs"][0]
    assert ref["source_id"] == "doc"
    assert ref["source_version"] == "v1"
    assert ref["page_number"] == 2
    assert ref["checksum_sha256"] == "a" * 64
    assert ref["trust"] == "UNTRUSTED_EVIDENCE"


def test_offline_quality_review_produces_unverified_candidates(session, context):
    service = AgentWorkflowService(session)
    record = reach_quality_review(service, context, "analysis-quality-fake")
    facts = service.quality_assessor.assess(record.snapshot)
    assert facts.candidate_findings
    assert facts.assessment["provider"] == "fake"
    assert facts.assessment["findings"][0]["verification_status"] == "UNVERIFIED_CANDIDATE"
    assert not service.quality_gate.project(facts).allowed


def test_blocked_quality_review_is_persisted(session, context):
    service = AgentWorkflowService(session)
    record = reach_quality_review(service, context, "analysis-quality-persist")
    workflow_id = record.id
    session.expire_all()
    snapshot = service.get(workflow_id, context).snapshot
    assert snapshot["quality_assessment"]["provider"] == "fake"
    assert snapshot["quality_assessment"]["findings"][0]["origin"] == "LLM_CANDIDATE"
    assert snapshot["quality_gate"]["reason"] == "INSUFFICIENT_EVIDENCE"


def test_finding_disposition_preserves_formal_gate(session, context):
    service = AgentWorkflowService(session)
    record = reach_quality_review(service, context, "analysis-disposition")
    finding_id = record.snapshot["quality_assessment"]["findings"][0]["finding_id"]
    updated = service.dispose_finding(
        record.id, context, record.state_version, "dispose-1", finding_id, "CONFIRM"
    )
    assert updated.snapshot["quality_gate"]["reason"] == "INSUFFICIENT_EVIDENCE"
    assert finding_id in updated.snapshot["quality_gate"]["blocking_finding_ids"]
    assert updated.snapshot["quality_assessment"]["findings"][0]["decided_by"] == context.analyst_id


def test_ai_runs_outside_transaction(session, context):
    class Coach(FakeAgentTaskAdapter):
        def suggest_next_questions(self, task_context):
            assert not session.in_transaction()
            return super().suggest_next_questions(task_context)

    class Quality(PassingQualityAssessmentAdapter):
        def assess(self, workflow_snapshot):
            assert not session.in_transaction()
            return super().assess(workflow_snapshot)

    service = AgentWorkflowService(session, agent=Coach(), quality_assessor=Quality())
    record = reach_quality_review(service, context, "transaction-boundary")
    assert record.snapshot["ai_provenance"]["context_state_version"] == 1
    fact = record.snapshot["confirmed_facts"][0]
    service.update_process_fact(record.id, context, 3, "edit", fact["fact_id"], "Revised")


def test_artifact_command_migrates_and_replays(session, context):
    service = AgentWorkflowService(session)
    record = service.start(context, "artifact-migration")
    data = {"kind": "AS_IS", "data": {"label": "Receive request", "order": 1}}
    result = service.artifact_command(record.id, context, 1, "create", "create", data)
    assert result.state_version == 2
    assert result.snapshot["schema_version"] == 2
    assert len(result.snapshot["as_is"]) == 1
    replay = service.artifact_command(record.id, context, 1, "create", "create", data)
    assert replay.state_version == 2
    with pytest.raises(WorkflowConflict):
        service.artifact_command(record.id, context, 1, "stale", "create", data)


def test_artifact_replay_returns_original_response_after_later_write(session, context):
    service = AgentWorkflowService(session)
    record = service.start(context, "artifact-replay-history")
    workflow_id = record.id
    data = {"kind": "AS_IS", "data": {"label": "Receive request", "order": 1}}
    original = service.artifact_command(workflow_id, context, 1, "first", "create", data)
    original_id = original.snapshot["as_is"][0]["id"]
    service.artifact_command(workflow_id, context, 2, "second", "create", data)
    replay = service.artifact_command(workflow_id, context, 1, "first", "create", data)
    assert replay.state_version == 2
    assert len(replay.snapshot["as_is"]) == 1
    assert replay.snapshot["as_is"][0]["id"] == original_id
    assert service.get(workflow_id, context).state_version == 3
    with pytest.raises(WorkflowConflict):
        service.artifact_command(workflow_id, context, 2, "first", "create", data)
