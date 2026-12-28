"""V4 review history and read-side freshness; no authority promotion."""
from app.agent.artifacts import ArtifactSnapshot, now
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.evidence_first import check_size, fail, integer, read_manifest, string
from app.agent.evidence_first_service import (
    _guard,
    _mandatory,
    _prerequisites,
    _write_guard,
    resolve_pack,
)
from app.agent.evidence_import import check_import_freshness, draft_runs

ACTIONS = {"ANSWER", "DEFER", "REOPEN", "DISCARD"}


def validate_reviews(manifest, project, analysis):
    events = manifest.get("review_events", [])
    if not isinstance(events, list) or len(events) > 500:
        raise fail()
    drafts = draft_runs(manifest, project, analysis)
    imports = {e["draft_id"]: e["state_version"] for e in manifest.get("import_events", [])}
    latest, discarded, last = {}, set(), 0
    for event in events:
        if not isinstance(event, dict) or set(event) != {
            "draft_id", "revision", "exception_index", "action", "reason",
            "state_version", "actor", "at", "operation_id",
        }:
            raise fail()
        ident = string(event["draft_id"], 128)
        string(event["reason"], 4000)
        string(event["actor"], 128)
        string(event["at"], 64)
        string(event["operation_id"], 128)
        revision = integer(event["state_version"], 2)
        action, index = event["action"], event["exception_index"]
        if (ident not in drafts or ident in discarded or revision <= last
                or revision <= drafts[ident][1]["state_version"]
                or integer(event["revision"], 1) != 1
                or not isinstance(action, str) or action not in ACTIONS):
            raise fail()
        last = revision
        if action == "DISCARD":
            if index is not None or ident in imports:
                raise fail()
            discarded.add(ident)
        else:
            integer(index)
            if index >= len(drafts[ident][1]["draft"]["exceptions"]):
                raise fail()
            key = (ident, index)
            previous = latest.get(key)
            if (action == "REOPEN" and (not previous or previous["action"] == "REOPEN")
                    or action != "REOPEN" and previous and previous["action"] == action):
                raise fail()
            latest[key] = event
    return latest, discarded


def review_draft(service, context, workflow_id, version, operation_id,
                 draft_id, revision, index, action, reason):
    _guard()
    string(operation_id, 128)
    record = service.get(workflow_id, context)
    repo = service.repository
    payload = {"command": "v4_review", "expected_version": version, "draft_id": draft_id,
               "revision": revision, "exception_index": index, "action": action,
               "reason": reason}
    replay = repo.replay_record(record, operation_id, payload)
    if replay is not None:
        return replay
    _write_guard(record, version)
    manifest = read_manifest(record.snapshot, record.project_id, record.analysis_id)
    manifest.setdefault("review_events", []).append({
        "draft_id": draft_id, "revision": revision, "exception_index": index,
        "action": action, "reason": reason, "state_version": version+1,
        "actor": context.analyst_id, "at": now(), "operation_id": operation_id,
    })
    validate_reviews(manifest, record.project_id, record.analysis_id)
    domain = ArtifactSnapshot(record.snapshot, context.analyst_id)
    domain.snapshot["evidence_first"] = manifest
    # An answer is a review note, not a confirmed fact or clearance of a gate.
    domain.invalidate_quality()
    check_size(domain.snapshot)
    record.snapshot = domain.snapshot
    return repo.save(record, version, operation_id, payload, {})


def freshness(service, context, workflow_id):
    """Explicit read-only check, no provider and no change of stored statuses."""
    record = service.get(workflow_id, context)
    if "evidence_first" not in record.snapshot:
        raise WorkflowPolicyError("No V4 source catalogue.")
    manifest = read_manifest(record.snapshot, record.project_id, record.analysis_id)
    drafts = draft_runs(manifest, record.project_id, record.analysis_id)
    _, discarded = validate_reviews(manifest, record.project_id, record.analysis_id)
    imported = {e["draft_id"] for e in manifest.get("import_events", [])}
    result = {}
    current = None
    try:
        current = resolve_pack(service, record, "AS_IS_DRAFT", "", sources_only=True)
    except (WorkflowPolicyError, WorkflowConflict):
        pass
    mandatory = _mandatory(record.snapshot)
    for ident, (stage, _) in drafts.items():
        pack = stage["pack"]
        if ident in discarded:
            result[ident] = "DISCARDED"
        elif ident in imported:
            result[ident] = "IMPORTED"
        elif current is None or current["coverage"]["unavailable_units"]:
            result[ident] = "UNAVAILABLE"
        else:
            try:
                constraints = mandatory + _prerequisites(record.snapshot, pack["task"])
                result[ident] = (
                    "CURRENT" if current["catalogue_digest"] == pack["catalogue_digest"]
                    and constraints == pack["context"]["mandatory"] else "STALE"
                )
            except WorkflowPolicyError:
                result[ident] = "STALE"
    domain = ArtifactSnapshot(record.snapshot, record.analyst_id)
    artifacts = {}
    for event in manifest.get("import_events", []):
        for ref in event["artifacts"]:
            item = domain.get(ref["kind"], ref["id"])
            if item["status"] in ("REJECTED", "SUPERSEDED"):
                artifacts[ref["id"]] = "INACTIVE"
                continue
            try:
                check_import_freshness(service, record, target=(ref["kind"], ref["id"]))
                artifacts[ref["id"]] = "CURRENT"
            except (WorkflowPolicyError, WorkflowConflict):
                artifacts[ref["id"]] = "STALE"
    return {"state_version": record.state_version, "drafts": result, "artifacts": artifacts}
