import hashlib
import json

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.agent.errors import WorkflowConflict, WorkflowNotFound
from app.agent.models import WorkflowOperationRecord, WorkflowRecord


class WorkflowRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, **values) -> WorkflowRecord:
        record = WorkflowRecord(**values)
        self.session.add(record)
        self.session.flush()
        return record

    def get(self, workflow_id: str, project_id: str) -> WorkflowRecord:
        record = self.session.scalar(
            select(WorkflowRecord).where(
                WorkflowRecord.id == workflow_id,
                WorkflowRecord.project_id == project_id,
            )
        )
        if record is None:
            raise WorkflowNotFound()
        return record

    @staticmethod
    def fingerprint(payload: dict) -> str:
        serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(serialized.encode()).hexdigest()

    def find_operation(self, workflow_id: str, operation_id: str):
        with self.session.no_autoflush:
            return self.session.scalar(
                select(WorkflowOperationRecord).where(
                    WorkflowOperationRecord.workflow_id == workflow_id,
                    WorkflowOperationRecord.operation_id == operation_id,
                )
            )

    def replay(self, workflow_id: str, operation_id: str, payload: dict) -> bool:
        previous = self.find_operation(workflow_id, operation_id)
        if previous is None:
            return False
        if previous.request_fingerprint != self.fingerprint(payload):
            raise WorkflowConflict("Operation ID was reused with different input.")
        return True

    def replay_record(self, record, operation_id, payload):
        if not self.replay(record.id, operation_id, payload):
            return None
        previous = self.find_operation(record.id, operation_id)
        values = previous.outcome.get("record")
        if values is None:
            raise WorkflowConflict("Historical operation has no recorded response.")
        return WorkflowRecord(**values)

    def save(
        self,
        record: WorkflowRecord,
        expected_version: int,
        operation_id: str,
        payload: dict,
        outcome: dict,
    ) -> WorkflowRecord:
        from app.config import settings

        if settings.knowledge_policy_version == "v3":
            from app.agent.knowledge_capture import check_snapshot_size, read_capture

            read_capture(record.snapshot, record.project_id, record.analysis_id)
            check_snapshot_size(record.snapshot)
        if "evidence_first" in record.snapshot:
            from app.agent.evidence_first import check_size, read_manifest

            read_manifest(record.snapshot, record.project_id, record.analysis_id)
            if settings.knowledge_policy_version != "v4":
                from app.agent.errors import WorkflowPolicyError

                raise WorkflowPolicyError("V4 analysis is read-only in this configuration.")
            check_size(record.snapshot)
        values = {
            "snapshot": record.snapshot,
            "status": record.status,
            "step": record.step,
            "state_version": expected_version + 1,
        }
        with self.session.no_autoflush:
            result = self.session.execute(
                update(WorkflowRecord)
                .where(
                    WorkflowRecord.id == record.id,
                    WorkflowRecord.project_id == record.project_id,
                    WorkflowRecord.state_version == expected_version,
                )
                .values(**values)
            )
        if result.rowcount != 1:
            self.session.rollback()
            raise WorkflowConflict()

        self.session.add(
            WorkflowOperationRecord(
                workflow_id=record.id,
                operation_id=operation_id,
                request_fingerprint=self.fingerprint(payload),
                outcome={**outcome, "record": {
                    "id": record.id, "analysis_id": record.analysis_id,
                    "project_id": record.project_id, "analyst_id": record.analyst_id,
                    **values,
                }},
            )
        )
        self.session.commit()
        self.session.refresh(record)
        return record
