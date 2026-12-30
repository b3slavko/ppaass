"""Shared V4 synthesis command, with staged input and CAS finalization."""
from app.agent.artifacts import now
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.evidence_first import check_size, digest, encode, read_manifest, string
from app.agent.evidence_first_service import _guard, _write_guard, retrieve
from app.agent.evidence_synthesis import (
    MAX_RUN_EVENTS,
    MAX_RUNS,
    MODEL,
    FakeEvidenceAdapter,
    contract,
    run_identity,
    validate_runs,
    validate_stage_output,
)
from app.ai.gateway import AIError, AIGateway, TaskModel


def synthesize(service, context, workflow_id, version, operation_id, task_kind, query):
    """Public command: always MOCK, no client-selected execution capability."""
    return _synthesize(service, context, workflow_id, version, operation_id, task_kind, query)


def _synthesize(service, context, workflow_id, version, operation_id, task_kind, query,
                *, executor=None):
    """Internal orchestration; only the isolated runner supplies a LIVE executor.

    Pending attempts are durable. A retry of an interrupted attempt returns
    its saved pending state, never another invocation.
    """
    _guard()
    prompt, schema, system, output_schema = contract(task_kind)
    string(operation_id, 128)
    string(query, 1000, empty=True)
    if operation_id.startswith("v4-finish-"):
        raise WorkflowPolicyError("Reserved synthesis operation ID.")
    repo = service.repository
    record = service.get(workflow_id, context)
    command = {"AS_IS_DRAFT": "v4_asis_synthesis",
               "FINDINGS_DRAFT": "v4_findings_synthesis",
               "RECOMMENDATIONS_DRAFT": "v4_recommendations_synthesis"}[task_kind]
    payload = {"command": command, "expected_version": version, "query": query}
    if executor is not None:
        payload["experiment"] = executor.identity
    ident = run_identity(record.project_id, record.analysis_id, operation_id)
    finish_id = "v4-finish-" + digest(ident)
    finish_payload = {"command": "v4_synthesis_finish", "run_id": ident}
    replay = repo.replay_record(record, operation_id, payload)
    if replay is not None:
        return repo.replay_record(record, finish_id, finish_payload) or replay
    _write_guard(record, version)
    if "evidence_first" not in record.snapshot:
        raise WorkflowPolicyError("No V4 source catalogue.")
    manifest = read_manifest(record.snapshot, record.project_id, record.analysis_id)
    events = manifest.setdefault("run_events", [])
    runs = validate_runs(events, record.project_id, record.analysis_id)
    if (len(runs) >= MAX_RUNS or len(events) + 2 > MAX_RUN_EVENTS
            or repo.find_operation(workflow_id, finish_id) is not None):
        raise WorkflowPolicyError("Synthesis capacity or operation conflict.")
    from app.agent.evidence_import import check_import_freshness

    check_import_freshness(service, record)
    pack = retrieve(service, context, workflow_id, version, task_kind, query)
    stage = {
        "run_id": ident, "operation_id": operation_id, "state_version": version+1,
        "status": "PENDING", "at": now(), "actor": context.analyst_id, "pack": pack,
        "model": MODEL, "prompt_version": prompt, "schema_version": schema,
    }
    if executor is not None:
        stage.update(executor.stage(service, record, operation_id, pack))
    events.append(stage)
    snapshot = {**record.snapshot, "evidence_first": manifest}
    check_size(snapshot)
    record.snapshot = snapshot
    repo.save(record, version, operation_id, payload, {})
    repo.session.rollback()

    from app.agent.evidence_live_extract import VERSIONS, validate_extraction

    extraction = stage.get("live", {}).get("config_version") in VERSIONS
    reason, output, draft = None, None, None
    try:
        if executor is None:
            task = TaskModel("EVIDENCE_SYNTHESIS", "fake", MODEL, "", None,
                             versions=(prompt, schema))
            result = AIGateway(adapter=FakeEvidenceAdapter()).invoke(
                task, system + "\nSchema: " + encode(output_schema.model_json_schema()),
                encode(pack["context"]),
            )
            if (result.provider, result.model, result.prompt_version, result.schema_version) != (
                "fake", MODEL, prompt, schema,
            ):
                raise WorkflowPolicyError("Unexpected synthesis adapter metadata.")
        else:
            result = executor.invoke(service, context, workflow_id, stage)
        if extraction:
            validate_extraction(pack, result.content, stage["live"]["config_version"])
        else:
            draft = validate_stage_output(stage, result.content)
        output = result.content
    except AIError:
        reason = "ADAPTER_FAILED"
    except WorkflowPolicyError:
        reason = "INVALID_OUTPUT"

    current = service.get(workflow_id, context)
    if current.status == "COMPLETED":
        raise WorkflowConflict("Synthesis attempt interrupted by workflow completion.")
    manifest = read_manifest(current.snapshot, current.project_id, current.analysis_id)
    events = manifest.setdefault("run_events", [])
    runs = validate_runs(events, current.project_id, current.analysis_id)
    if ident not in runs or runs[ident][0] != stage or runs[ident][1] is not None:
        raise WorkflowConflict("Synthesis attempt state changed.")
    status = "FAILED" if reason else "DRAFT"
    if current.state_version != version+1:
        status, reason = "STALE", "WORKFLOW_CHANGED"
    else:
        try:
            fresh = retrieve(service, context, workflow_id, current.state_version,
                             task_kind, query)
            if (fresh["catalogue_digest"] != pack["catalogue_digest"]
                    or fresh["context"] != pack["context"]):
                status, reason = "STALE", "SOURCE_CHANGED"
        except WorkflowPolicyError:
            status, reason = "STALE", "SOURCE_CHANGED"
    if status != "DRAFT":
        output, draft = None, None
    elif extraction:
        status = "EXTRACTED"
    else:
        draft = {**draft, "draft_id": "draft-" + digest(ident), "revision": 1,
                 "pack_id": pack["pack_id"]}
    finish = {
        "run_id": ident, "state_version": current.state_version+1, "at": now(),
        "status": status, "reason": reason, "output": output,
        "output_digest": digest(output) if output is not None else None, "draft": draft,
    }
    if executor is not None:
        finish["live"] = executor.metadata()
    events.append(finish)
    snapshot = {**current.snapshot, "evidence_first": manifest}
    try:
        check_size(snapshot)
    except WorkflowPolicyError:
        # Preserve stage and record a bounded failure if full output cannot fit.
        finish.update(status="FAILED", reason="INVALID_OUTPUT", output=None,
                      output_digest=None, draft=None)
        check_size(snapshot)
    if len(events) > MAX_RUN_EVENTS:
        raise WorkflowConflict("Synthesis history capacity changed.")
    if executor is not None and finish["status"] not in ("DRAFT", "EXTRACTED"):
        executor.stop()
    current.snapshot = snapshot
    return repo.save(current, current.state_version, finish_id, finish_payload, {})


def synthesize_asis(service, context, workflow_id, version, operation_id, query):
    """Preserve the original AS-IS command and replay contract."""
    return synthesize(service, context, workflow_id, version, operation_id,
                      "AS_IS_DRAFT", query)
