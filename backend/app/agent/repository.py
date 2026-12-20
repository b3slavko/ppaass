import hashlib
import json
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.agent.errors import WorkflowConflict, WorkflowNotFound
from app.agent.models import WorkflowOperationRecord, WorkflowRecord
class WorkflowRepository:
    def __init__(self, session: Session): self.session = session
    def create(self, **values) -> WorkflowRecord:
        record = WorkflowRecord(**values); self.session.add(record); self.session.flush(); return record
    def get(self, workflow_id: str, project_id: str) -> WorkflowRecord:
        record = self.session.scalar(select(WorkflowRecord).where(
            WorkflowRecord.id == workflow_id, WorkflowRecord.project_id == project_id))
        if record is None: raise WorkflowNotFound()
        return record
    def find_operation(self, workflow_id: str, operation_id: str):
        return self.session.scalar(select(WorkflowOperationRecord).where(
            WorkflowOperationRecord.workflow_id == workflow_id,
            WorkflowOperationRecord.operation_id == operation_id))
    @staticmethod
    def fingerprint(payload: dict) -> str:
        return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    def save(self, record: WorkflowRecord, expected_version: int, operation_id: str,
             payload: dict, outcome: dict) -> WorkflowRecord:
        fingerprint = self.fingerprint(payload)
        previous = self.find_operation(record.id, operation_id)
        if previous is not None:
            if previous.request_fingerprint != fingerprint: raise WorkflowConflict("Operation ID was reused with different input.")
            self.session.refresh(record); return record
        result = self.session.execute(update(WorkflowRecord).where(
            WorkflowRecord.id == record.id, WorkflowRecord.project_id == record.project_id,
            WorkflowRecord.state_version == expected_version).values(
            snapshot=record.snapshot, status=record.status, step=record.step,
            state_version=expected_version + 1))
        if result.rowcount != 1:
            self.session.rollback(); raise WorkflowConflict()
        self.session.add(WorkflowOperationRecord(workflow_id=record.id, operation_id=operation_id,
            request_fingerprint=fingerprint, outcome=outcome))
        self.session.commit(); self.session.refresh(record); return record
