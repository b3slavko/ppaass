from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.models import WorkflowRecord
from app.agent.policy import TransitionPolicy
from app.agent.ports import AgentTaskPort, FakeAgentTaskAdapter
from app.agent.repository import WorkflowRepository
from app.auth.context import RequestContext
class AgentWorkflowService:
    def __init__(self, session: Session, agent: AgentTaskPort | None = None):
        self.repository = WorkflowRepository(session); self.agent = agent or FakeAgentTaskAdapter()
        self.policy = TransitionPolicy()
    def start(self, context: RequestContext, operation_id: str) -> WorkflowRecord:
        if not operation_id or len(operation_id) > 128: raise WorkflowPolicyError("A valid operation ID is required.")
        existing = self.repository.session.scalar(select(WorkflowRecord).where(
            WorkflowRecord.project_id == context.project_id, WorkflowRecord.analysis_id == operation_id))
        if existing: return existing
        snapshot = {"checkpoints": [{"id": str(uuid4()), "kind": "INITIAL_PROCESS_INPUT",
            "status": "PENDING", "bound_version": 1}], "messages": [],
            "candidate_suggestions": [], "confirmed_facts": []}
        record = self.repository.create(analysis_id=operation_id, project_id=context.project_id,
            analyst_id=context.analyst_id, status="AWAITING_ANALYST_INPUT",
            step="DEFINE_PROCESS_SCOPE", state_version=1, snapshot=snapshot)
        self.repository.session.commit(); self.repository.session.refresh(record); return record
    def get(self, workflow_id: str, context: RequestContext) -> WorkflowRecord:
        return self.repository.get(workflow_id, context.project_id)
    def respond(self, workflow_id: str, context: RequestContext, expected_version: int,
                operation_id: str, checkpoint_id: str, response: str, decision: str) -> WorkflowRecord:
        record = self.get(workflow_id, context)
        if record.analyst_id != context.analyst_id: raise WorkflowPolicyError("Only the analysis analyst may answer its checkpoint.")
        if not response.strip() or len(response) > 4000: raise WorkflowPolicyError("Checkpoint response must contain 1–4000 characters.")
        if decision not in {"ACCEPT", "REJECT"}: raise WorkflowPolicyError("Decision must be ACCEPT or REJECT.")
        if record.state_version != expected_version: raise WorkflowConflict()
        checkpoints = record.snapshot["checkpoints"]
        checkpoint = next((item for item in checkpoints if item["id"] == checkpoint_id), None)
        if checkpoint is None or checkpoint["status"] != "PENDING" or checkpoint["bound_version"] != expected_version:
            raise WorkflowConflict("Checkpoint is stale, unknown or already answered.")
        command = "submit_initial_input" if record.status == "AWAITING_ANALYST_INPUT" else "review_suggestions"
        transition = self.policy.evaluate(record.status, command, checkpoint["status"])
        if not transition.allowed: raise WorkflowPolicyError(transition.reason)
        payload = {"checkpoint_id": checkpoint_id, "response": response, "decision": decision,
                   "expected_version": expected_version}
        checkpoint["status"] = "ACCEPTED" if decision == "ACCEPT" else "REJECTED"
        checkpoint["response"] = response; checkpoint["decided_by"] = context.analyst_id
        record.snapshot["messages"].append({"role": "analyst", "content": response,
                                             "decision": decision, "checkpoint_id": checkpoint_id})
        if command == "submit_initial_input":
            suggestions = self.agent.suggest_next_questions(response)
            record.snapshot["candidate_suggestions"] = list(suggestions.suggestions)
            record.snapshot["ai_provenance"] = {"provider": suggestions.provider,
                "model": suggestions.model, "prompt_version": suggestions.prompt_version,
                "schema_version": suggestions.schema_version, "trusted": False}
            record.status = "AWAITING_SUGGESTION_REVIEW"; record.step = "REVIEW_AGENT_SUGGESTIONS"
            checkpoints.append({"id": str(uuid4()), "kind": "SUGGESTION_REVIEW",
                "status": "PENDING", "bound_version": expected_version + 1})
        elif decision == "ACCEPT":
            record.snapshot["confirmed_facts"].append({"text": response,
                "confirmed_by": context.analyst_id, "checkpoint_id": checkpoint_id})
            record.status = "READY_TO_COMPLETE"; record.step = "ANALYST_CONFIRMED_SCOPE"
        else:
            record.status = "AWAITING_ANALYST_INPUT"; record.step = "REFINE_PROCESS_SCOPE"
            checkpoints.append({"id": str(uuid4()), "kind": "INITIAL_PROCESS_INPUT",
                "status": "PENDING", "bound_version": expected_version + 1})
        outcome = {"status": record.status, "step": record.step, "next_version": expected_version + 1}
        return self.repository.save(record, expected_version, operation_id, payload, outcome)
