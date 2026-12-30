"""Isolated experimental V4 workflow core. No HTTP entrypoint or resume."""
from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import RLock
from uuid import uuid4

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import digest
from app.agent.evidence_first_service import (
    attach_source,
    resolve_pack,
    retrieve,
    save_source_turn,
)
from app.agent.evidence_import import import_draft
from app.agent.evidence_live_executor import LiveEvidenceExecutor
from app.agent.evidence_synthesis_service import _synthesize
from app.agent.service import AgentWorkflowService
from app.ai.gateway import AIError
from app.ai.v4_live_bundle import read_bundle
from app.ai.v4_live_guard import DurableRunBudget, _exclusive_bytes, check_consent, denied
from app.auth.context import RequestContext
from app.config import settings
from app.documents.models import DocumentBase
from app.documents.pdf import PdfTextExtractor
from app.documents.storage import LocalFileStorageProvider
from app.documents.uploads import UploadedDocuments


@dataclass
class _CaseState:
    context: RequestContext
    workflow_id: str
    version: int
    snapshot_digest: str
    catalogue_digest: str


class IsolatedEvidenceRun:
    """One local trusted operator, owned DB/storage, no arbitrary source edits.

    The CLI must run preflight against the actual checkout before creating
    this core, then select in-process V4 MOCK once, before importing/dispatching.
    """

    @classmethod
    def create(cls, root: Path, consent, bundle, api_key, *, clock=lambda: datetime.now(UTC)):
        # Revalidate the exact approved bytes, including expiry. Actual git/root
        # preflight is the responsibility of the non-public CLI entrypoint.
        verified = check_consent(consent.raw, consent.digest, bundle,
                                 consent.public()["commit"], now=clock())
        if consent != verified:
            raise denied()
        cases = read_bundle(bundle, consent)
        if (settings.environment != "local" or settings.knowledge_policy_version != "v4"
                or settings.ai_mode != "mock" or settings.ai_live_authorized
                or settings.ai_automated_test
                or settings.ai_base_url != "https://api.openai.com/v1"
                or not isinstance(api_key, str)
                or not api_key.strip() or api_key.encode() in bundle
                or (consent.public().get("schema_version") >= 2
                    and consent.public()["journal_root"] != str(root))
                or not root.is_dir() or root.is_symlink() or root.stat().st_mode & 0o077):
            raise denied()
        budget = DurableRunBudget.create(root, consent, clock=clock)
        try:
            _exclusive_bytes(budget.directory/"bundle.json", bundle)
            (budget.directory/"responses").mkdir(mode=0o700)
            database = budget.directory/"workflow.sqlite3"
            # Exclusive file creation; never bind to configured app database.
            with database.open("xb"):
                pass
            database.chmod(0o600)
            engine = create_engine(URL.create("sqlite", database=str(database)))
            DocumentBase.metadata.create_all(engine)
            session = Session(engine, expire_on_commit=False)
            storage = LocalFileStorageProvider(budget.directory/"documents")
            service = AgentWorkflowService(
                session, evidence_documents=UploadedDocuments(
                    session, storage, PdfTextExtractor(max_bytes=2_000_000, max_pages=250),
                ),
            )
            return cls(budget, cases, api_key, engine, session, service, clock)
        except Exception:
            budget.stop()
            raise

    def __init__(self, budget, cases, api_key, engine, session, service, clock):
        self._budget = budget
        self._cases = cases
        self._api_key = api_key
        self._engine = engine
        self._session = session
        self._service = service
        self._clock = clock
        self._states = {}
        self._ops = {o["id"]: o for o in budget._consent.public()["operations"]}
        self._lock = RLock()
        self._closed = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        with self._lock:
            if not self._closed:
                try:
                    self._budget.stop()
                finally:
                    self._session.close()
                    self._engine.dispose()
                    self._closed = True

    def budget_snapshot(self):
        return self._budget.snapshot()

    def _active(self):
        if (self._closed or self._budget.snapshot()["stopped"]
                or self._clock() >= self._budget._consent.expires
                or settings.environment != "local" or settings.ai_mode != "mock"
                or settings.knowledge_policy_version != "v4"
                or settings.ai_live_authorized or settings.ai_automated_test):
            raise AIError("AI_TEST_STOPPED", "Experimental run unavailable.")

    def _state(self, operation_id):
        op = self._ops.get(operation_id)
        if op is None or self._closed:
            raise denied()
        state = self._states.get((op["case"], op["repeat"]))
        if state is None:
            raise denied()
        return op, state

    def _record(self, state):
        self._session.expire_all()
        record = self._service.get(state.workflow_id, state.context)
        if (record.state_version != state.version
                or digest(record.snapshot) != state.snapshot_digest):
            self._budget.stop()
            raise denied()
        return record

    @staticmethod
    def _remember(state, record):
        state.version = record.state_version
        state.snapshot_digest = digest(record.snapshot)

    def prepare(self, case_id, repeat):
        """Create a fresh analysis from frozen inline bytes; no arbitrary paths."""
        with self._lock:
            self._active()
            slot = (case_id, repeat)
            if (slot in self._states or type(repeat) is not int
                    or not any((o["case"], o["repeat"]) == slot for o in self._ops.values())):
                raise denied()
            case = self._cases[case_id]
            ctx = RequestContext("kf4-evaluator", "kf4-"+str(uuid4()), "kf4-experiment")
            try:
                record = self._service.start(ctx, str(uuid4()))
                for i, note in enumerate(case["notes"]):
                    record = save_source_turn(
                        self._service, ctx, record.id, record.state_version,
                        f"intake-note-{i}", {"message": note},
                    )
                for i, doc in enumerate(case["documents"]):
                    version, _ = self._service.evidence_documents.upload(
                        ctx.project_id, doc["id"]+".txt", doc["text"].encode("utf-8"),
                    )
                    record = attach_source(
                        self._service, ctx, record.id, record.state_version,
                        f"intake-doc-{i}", version.document_id, version.id,
                    )
                catalogue = resolve_pack(self._service, record, "AS_IS_DRAFT", "",
                                         sources_only=True)
                if catalogue["coverage"]["unavailable_units"]:
                    raise denied()
                self._states[slot] = _CaseState(
                    ctx, record.id, record.state_version, digest(record.snapshot),
                    catalogue["catalogue_digest"],
                )
                return deepcopy(record.snapshot)
            except Exception:
                self._budget.stop()
                raise

    @staticmethod
    def _result(record, operation_id):
        events = record.snapshot["evidence_first"].get("run_events", [])
        for i, stage in enumerate(events):
            if stage.get("operation_id") == operation_id:
                if i+1 < len(events) and events[i+1]["run_id"] == stage["run_id"]:
                    return events[i+1]
                return stage
        return None

    def synthesize(self, operation_id):
        with self._lock:
            op, state = self._state(operation_id)
            record = self._record(state)
            previous = self._result(record, operation_id)
            if previous is not None:
                # Replay has no provider path, even after a failed/stopped attempt.
                return deepcopy(previous)
            self._active()
            query = self._cases[op["case"]]["queries"][op["task"]]
            try:
                current = resolve_pack(self._service, record, "AS_IS_DRAFT", "", sources_only=True)
                if (current["catalogue_digest"] != state.catalogue_digest
                        or current["coverage"]["unavailable_units"]):
                    raise denied()
            except Exception:
                self._budget.stop()
                self._session.rollback()
                raise
            # Prerequisite failure happens before stage/reservation and may be
            # corrected through explicit import/review, not an automatic retry.
            try:
                pack = retrieve(self._service, state.context, record.id,
                                record.state_version, op["task"], query)
            except WorkflowPolicyError:
                self._session.rollback()
                raise
            if (pack["catalogue_digest"] != state.catalogue_digest
                    or pack["coverage"]["unavailable_units"]):
                self._budget.stop()
                raise denied()
            executor = LiveEvidenceExecutor(self._budget, op, self._api_key, record, pack)
            try:
                saved = _synthesize(
                    self._service, state.context, record.id, record.state_version,
                    operation_id, op["task"], query, executor=executor,
                )
                self._remember(state, saved)
                return deepcopy(self._result(saved, operation_id))
            except Exception:
                self._budget.stop()
                raise

    def import_items(self, operation_id, keys, orders):
        with self._lock:
            self._active()
            op, state = self._state(operation_id)
            record = self._record(state)
            result = self._result(record, operation_id)
            if not result or result["status"] != "DRAFT":
                raise WorkflowPolicyError("A valid experimental draft is required.")
            draft = result["draft"]
            saved = import_draft(
                self._service, state.context, record.id, record.state_version,
                "import-"+operation_id, draft["draft_id"], draft["revision"], keys, orders,
            )
            self._remember(state, saved)
            return deepcopy(saved.snapshot)

    def operation_pack(self, operation_id):
        """Return the exact persisted pack for the local evaluator."""
        with self._lock:
            _, state = self._state(operation_id)
            record = self._record(state)
            events = record.snapshot["evidence_first"].get("run_events", [])
            pack = next(e["pack"] for e in events if e.get("operation_id") == operation_id)
            return deepcopy(pack)

    def _finding(self, operation_id, artifact_id, revision):
        op, state = self._state(operation_id)
        record = self._record(state)
        result = self._result(record, operation_id)
        if (op["task"] != "FINDINGS_DRAFT" or not result or result["status"] != "DRAFT"
                or type(revision) is not int):
            raise WorkflowPolicyError("Review a named imported finding.")
        imports = record.snapshot["evidence_first"].get("import_events", [])
        if not any(
            e["draft_id"] == result["draft"]["draft_id"]
            and any(r["id"] == artifact_id and r["revision"] == revision
                    and r["kind"] == "BUSINESS_FINDING" for r in e["artifacts"])
            for e in imports
        ):
            raise WorkflowPolicyError("Finding is not from this experimental draft.")
        for item in record.snapshot["business_findings"]:
            if (item["id"], item["revision"], item["status"]) == (artifact_id, revision, "DRAFT"):
                return state, record, result["draft"], item
        raise WorkflowPolicyError("Finding review is stale or already decided.")

    def review_token(self, operation_id, artifact_id, revision):
        """Exact review binding, not evidence that a human actually reviewed."""
        with self._lock:
            self._active()
            state, record, draft, item = self._finding(operation_id, artifact_id, revision)
            return digest([self._budget._consent.digest, record.id, state.version, draft, item])

    def confirm_finding(self, operation_id, artifact_id, revision, reviewed_token):
        with self._lock:
            self._active()
            state, record, draft, item = self._finding(operation_id, artifact_id, revision)
            expected = digest([self._budget._consent.digest, record.id, state.version, draft, item])
            if reviewed_token != expected:
                raise WorkflowPolicyError("Explicit current finding review is required.")
            saved = self._service.artifact_command(
                record.id, state.context, record.state_version, "review-"+str(uuid4()),
                "decide", {"kind": "BUSINESS_FINDING", "id": artifact_id,
                           "revision": revision, "decision": "CONFIRM",
                           "reason": "Explicit experimental evaluator review: "+expected},
            )
            self._remember(state, saved)
            return deepcopy(saved.snapshot)
