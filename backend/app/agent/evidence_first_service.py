"""V4 test-gated source intake and authorized catalogue resolution.

No public attachment/task endpoint yet. Callers must use the workflow service
and request context; source IDs and checksum are resolved on the server.
"""
from uuid import uuid4

from app.agent.artifacts import ArtifactSnapshot, now
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.evidence_first import (
    MAX_FRAGMENTS,
    Fragment,
    active_attachments,
    build_pack,
    check_size,
    read_manifest,
    set_attachment,
    string,
)
from app.agent.trial_memory import register
from app.config import settings
from app.documents.errors import DocumentPipelineError
from app.documents.uploads import UploadedDocuments


def _guard():
    if (settings.knowledge_policy_version != "v4" or settings.ai_mode != "mock"
            or settings.ai_live_authorized is not False):
        raise WorkflowPolicyError("Evidence-First is restricted to the V4 MOCK test harness.")


def _domain(record, context):
    # Do not silently convert an existing legacy analysis into V4.
    if "evidence_first" not in record.snapshot and record.state_version != 1:
        raise WorkflowPolicyError("Start a separate V4 analysis.")
    domain = ArtifactSnapshot(record.snapshot, context.analyst_id)
    snapshot = domain.snapshot
    snapshot.setdefault("turns", [])
    snapshot["evidence_first"] = read_manifest(
        snapshot, record.project_id, record.analysis_id,
    )
    return domain


def _write_guard(record, version):
    if record.state_version != version:
        raise WorkflowConflict()
    if record.status == "COMPLETED":
        raise WorkflowPolicyError("Completed analyses are read-only.")


def save_source_turn(service, context, workflow_id, version, operation_id, data):
    _guard()
    if set(data) - {"message", "request_finding"} or data.get("request_finding"):
        raise WorkflowPolicyError("Use a separate explicit synthesis task.")
    message = string(data.get("message"), 4000)
    string(operation_id, 128)
    repo = service.repository
    record = service.get(workflow_id, context)
    payload = {"command": "v4_source_turn", "expected_version": version, "data": data}
    replay = repo.replay_record(record, operation_id, payload)
    if replay is not None:
        return replay
    _write_guard(record, version)
    domain = _domain(record, context)
    snapshot = domain.snapshot
    stamp = now()
    snapshot["turns"].append({
        "id": str(uuid4()), "operation_id": operation_id, "state_version": version+1,
        "message": message, "reply": "Zapisano materiał źródłowy. Wybierz zadanie analityczne.",
        "mode": "mock", "knowledge_policy_version": "v4", "source_only": True,
        "source_actor": context.analyst_id, "started_at": stamp, "finished_at": stamp,
        "duration_ms": 0, "provider": "local", "model": "none",
        "prompt_version": "source-only-v1", "schema_version": "source-only-v1",
        "outcome": "success", "error_code": None, "warnings": [], "reviews": [],
        "proposals": [], "context": [], "invocation": None,
    })
    domain.invalidate_quality()
    check_size(snapshot)
    record.snapshot = snapshot
    record.step = "CONVERSATION"
    return repo.save(record, version, operation_id, payload, {"next_version": version+1})


def _resolve(documents, record, document_id, version_id):
    project = record.project_id
    document, version, extracted = documents.read_version(
        project, document_id, version_id, workflow_id=record.id,
    )
    locked = documents.repository.get_by_source(project, document.source_key)
    versions = documents.repository.list_versions(document_id) if locked else []
    if not locked or locked.id != document_id or not versions:
        raise WorkflowPolicyError("Document source unavailable.")
    return version, extracted, versions[-1].id


def attach_source(service, context, workflow_id, version, operation_id,
                  document_id, version_id, selected=True):
    """Explicit, version-bound attachment; not approval or source deletion."""
    _guard()
    for value in (operation_id, document_id, version_id):
        string(value, 128)
    if type(selected) is not bool:
        raise WorkflowPolicyError("Invalid source selection.")
    record = service.get(workflow_id, context)
    repo = service.repository
    payload = {"command": "v4_attach_source", "expected_version": version,
               "document_id": document_id, "version_id": version_id, "selected": selected}
    replay = repo.replay_record(record, operation_id, payload)
    if replay is not None:
        return replay
    _write_guard(record, version)
    domain = _domain(record, context)
    manifest = domain.snapshot["evidence_first"]
    if selected:
        documents = service.evidence_documents or UploadedDocuments.from_config(repo.session)
        doc_version, _, _ = _resolve(documents, record, document_id, version_id)
        checksum = doc_version.checksum_sha256
    else:
        matches = [e for e in active_attachments(manifest)
                   if (e["document_id"], e["version_id"]) == (document_id, version_id)]
        if len(matches) != 1:
            raise WorkflowPolicyError("Source is not selected in this analysis.")
        checksum = matches[0]["checksum"]
    domain.snapshot = set_attachment(
        domain.snapshot, record.project_id, record.analysis_id,
        {"document_id": document_id, "version_id": version_id, "checksum": checksum},
        selected, {"actor": context.analyst_id, "at": now(), "state_version": version+1},
    )
    domain.invalidate_quality()
    check_size(domain.snapshot)
    record.snapshot = domain.snapshot
    record.step = "CONVERSATION"
    return repo.save(record, version, operation_id, payload, {"next_version": version+1})


def _mandatory(snapshot):
    constraints = [{"kind": "SCOPE", "id": key, "revision": value["revision"],
                    "status": value["status"], "text": value["text"]}
                   for key, value in sorted(snapshot.get("scope", {}).items())]
    for event in register(snapshot.get("memory_events", [])).values():
        if event["status"] in ("CONFIRMED", "DECISION"):
            constraints.append({
                "kind": "REGISTER", "id": event["entry_id"],
                "revision": event["state_version"], "status": event["status"],
                "text": event["text"], "topic": event["topic"],
            })
    for name in ("as_is", "business_findings", "recommendations", "to_be"):
        for artifact in snapshot.get(name, []):
            if artifact["status"] == "CONFIRMED":
                constraints.append({"kind": name, "artifact": artifact})
    return constraints


def _prerequisites(snapshot, task):
    if task == "AS_IS_DRAFT":
        return []
    if task not in ("FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT"):
        raise WorkflowPolicyError("Unknown synthesis task.")
    findings = task == "FINDINGS_DRAFT"
    kind, collection = ("AS_IS", "as_is") if findings else (
        "BUSINESS_FINDING", "business_findings",
    )
    allowed = ("DRAFT", "CONFIRMED") if findings else ("CONFIRMED",)
    fields = ("label", "role", "order", "transitions", "unknowns") if findings else (
        "problem", "cause_hypothesis", "impact", "activity_ids", "support_status",
    )
    refs = [
        {"kind": "SYNTHESIS_PREREQUISITE", "artifact_kind": kind,
         "artifact_id": item["id"], "revision": item["revision"],
         "status": item["status"], "data": {key: item[key] for key in fields}}
        for item in snapshot.get(collection, []) if item["status"] in allowed
    ]
    if not refs:
        raise WorkflowPolicyError("Required current artifacts are missing.")
    return sorted(refs, key=lambda ref: ref["artifact_id"])


def retrieve(service, context, workflow_id, version, task, query):
    """Build pack without persistence or dispatch; task orchestration owns that later."""
    _guard()
    record = service.get(workflow_id, context)
    _write_guard(record, version)
    if "evidence_first" not in record.snapshot:
        raise WorkflowPolicyError("No V4 source catalogue.")
    return resolve_pack(service, record, task, query)


def resolve_pack(service, record, task, query, *, sources_only=False):
    """Read-only scoped re-resolution, including on compatible rollback."""
    manifest = read_manifest(record.snapshot, record.project_id, record.analysis_id)
    fragments, unavailable = [], []
    for turn in record.snapshot.get("turns", []):
        if turn.get("source_only") is True and turn.get("knowledge_policy_version") == "v4":
            if turn.get("source_actor") != record.analyst_id:
                raise WorkflowPolicyError("Source actor mismatch.")
            fragments.append(Fragment(
                record.project_id, record.analysis_id, "ANALYST_TURN", turn["id"],
                str(turn["state_version"]), 1, "message", turn["message"],
                attribution=record.analyst_id,
            ))
    documents = service.evidence_documents or UploadedDocuments.from_config(
        service.repository.session,
    )
    # Stable document ordering reduces lock-order variation.
    for ref in active_attachments(manifest):
        try:
            doc_version, extracted, latest = _resolve(
                documents, record, ref["document_id"], ref["version_id"],
            )
            if doc_version.checksum_sha256 != ref["checksum"]:
                raise WorkflowPolicyError("Attached source checksum changed.")
            if extracted.status != "SUCCEEDED" or not extracted.fragments:
                unavailable.append({**ref, "reason": "EXTRACTION_UNAVAILABLE"})
                continue
            if len(fragments) + len(extracted.fragments) + len(unavailable) > MAX_FRAGMENTS:
                raise WorkflowPolicyError("Source catalogue capacity exceeded.")
            for number, fragment in enumerate(extracted.fragments, 1):
                fragments.append(Fragment(
                    record.project_id, record.analysis_id, "DOCUMENT_FRAGMENT",
                    ref["document_id"], ref["version_id"], number, fragment.location,
                    fragment.text, checksum=ref["checksum"], current=latest == ref["version_id"],
                ))
        except DocumentPipelineError:
            unavailable.append({**ref, "reason": "SOURCE_UNAVAILABLE"})
    mandatory = [] if sources_only else (
        _mandatory(record.snapshot) + _prerequisites(record.snapshot, task)
    )
    return build_pack(record.project_id, record.analysis_id, record.state_version, task, query,
                      fragments, mandatory, unavailable=unavailable)
