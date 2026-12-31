"""Read-only reconciliation of a stopped or interrupted experimental run."""
import json
import os
import sqlite3
from contextlib import closing

from app.agent.evidence_first import digest, encode, read_manifest
from app.agent.evidence_synthesis import validate_runs
from app.ai.gateway import AIError
from app.ai.v4_live_bundle import read_bundle
from app.ai.v4_live_guard import denied, exact, identifier, read_consent, unique_pairs
from app.ai.v4_live_preflight import isolated_root


def private_path(path, *, directory=False):
    if (path.resolve() != path or (not path.is_dir() if directory else not path.is_file())):
        raise denied()
    stats = path.stat()
    if stats.st_uid != os.getuid() or stats.st_mode & 0o077:
        raise denied()
    return path


def private_bytes(path, limit):
    with private_path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise denied()
    return raw


def json_file(path):
    return json.loads(private_bytes(path, 500_000), object_pairs_hook=unique_pairs)


def recorded_files(directory, operations):
    if not directory.exists() and not directory.is_symlink():
        return {}
    result = {}
    for path in private_path(directory, directory=True).iterdir():
        if path.suffix != ".json" or path.stem not in operations:
            raise denied()
        result[path.stem] = json_file(path)
    return result


def workflow_history(database, operations, consent):
    if not database.exists() and not database.is_symlink():
        return [], {}
    uri = private_path(database).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
        records = db.execute(
            "SELECT id, project_id, analysis_id, state_version, snapshot FROM agent_workflows"
        ).fetchall()

    approved = consent.public()
    history, snapshots = {}, []
    for workflow_id, project, analysis, revision, raw in records:
        snapshot = json.loads(raw, object_pairs_hook=unique_pairs)
        manifest = read_manifest(snapshot, project, analysis)
        events = manifest.get("run_events", [])
        record_slot = None
        for stage, final in validate_runs(events, project, analysis).values():
            operation_id = stage["operation_id"]
            op = operations.get(operation_id)
            live = stage.get("live")
            if (not op or not live or operation_id in history
                    or live["experiment_id"] != consent.run_id
                    or live["consent_sha256"] != consent.digest
                    or live["bundle_sha256"] != approved["bundle_sha256"]
                    or (live["case"], live["repeat"], stage["pack"]["task"])
                    != (op["case"], op["repeat"], op["task"])):
                raise denied()
            model = approved["models"][op["task"]]
            if (stage["model"] != model["requested"]
                    or live["allowed_models"] != model["returned"]
                    or live["temperature"] != model["temperature"]
                    or live["reasoning_effort"] != model["reasoning_effort"]):
                raise denied()
            slot = (op["case"], op["repeat"])
            if record_slot is not None and record_slot != slot:
                raise denied()
            record_slot = slot
            history[operation_id] = (stage, final)
        snapshots.append({"workflow_id": workflow_id, "state_version": revision,
                          "slot": record_slot, "snapshot": snapshot})
    slots = [item["slot"] for item in snapshots if item["slot"] is not None]
    if len(slots) != len(set(slots)):
        raise denied()
    return snapshots, history


def reconcile(root, repository, commit, run_id, approved_digest):
    isolated_root(root, repository)
    if not identifier(run_id):
        raise denied()
    directory = private_path(root / run_id, directory=True)
    raw = private_bytes(directory / "consent.raw", 32_000)
    bundle = private_bytes(directory / "bundle.json", 2_000_000)
    consent = read_consent(raw, approved_digest, bundle, commit)
    approved = consent.public()
    if consent.run_id != run_id or approved.get("journal_root") != str(root):
        raise denied()
    read_bundle(bundle, consent)
    operations = {op["id"]: op for op in approved["operations"]}
    reservations = recorded_files(directory / "attempts", consent.operation_ids)
    receipts = recorded_files(directory / "responses", consent.operation_ids)
    snapshots, history = workflow_history(directory / "workflow.sqlite3", operations, consent)
    results, ordinals = [], []
    for op_id, op in operations.items():
        if approved["schema_version"] >= 3:
            results.append(reconcile_split(consent, op, history, reservations, receipts))
            ordinals.extend(item["ordinal"] for item in reservations.values())
            continue
        stage, final = history.get(op_id, (None, None))
        reservation, receipt = reservations.get(op_id), receipts.get(op_id)
        if op_id in reservations:
            if (not exact(reservation, "operation_id ordinal reserved_at context_sha256")
                    or reservation["operation_id"] != op_id
                    or type(reservation["ordinal"]) is not int):
                raise denied()
            ordinals.append(reservation["ordinal"])
            if stage and reservation["context_sha256"] != stage["live"]["context_digest"]:
                raise denied()
        if op_id in receipts:
            if not exact(receipt, "metadata response") or not isinstance(receipt["metadata"], dict):
                raise denied()
            if (receipt["metadata"].get("attempt_ordinal")
                    != (reservation or {}).get("ordinal")):
                raise denied()
            if receipt["response"] is not None and (
                not isinstance(receipt["response"], str)
                or digest(receipt["response"]) != receipt["metadata"].get("response_digest")
            ):
                raise denied()
        if final:
            if (receipt is None or receipt["metadata"] != final["live"]
                    or final["live"]["attempt_ordinal"] != (reservation or {}).get("ordinal")):
                raise denied()
            state = ("UNKNOWN_OUTCOME" if final["live"]["error_code"] == "AI_UNKNOWN_OUTCOME"
                     else final["status"])
        elif reservation:
            state = "UNKNOWN_OUTCOME"
        else:
            state = "PENDING_WITHOUT_RESERVATION" if stage else "NOT_STARTED"
        results.append({**op, "status": state, "reservation": reservation,
                        "receipt_metadata": receipt["metadata"] if receipt else None})
    used = len(reservations)
    if sorted(ordinals) != list(range(1, used + 1)) or used > consent.max_calls:
        raise denied()
    stop_path = directory / "stopped.json"
    stop = json_file(stop_path) if stop_path.exists() or stop_path.is_symlink() else None
    if stop is not None and not exact(stop, "at"):
        raise AIError("V4_JOURNAL_INCOMPLETE", "Experimental journal is incomplete.")
    return {
        "format": "ppaass-v4-live-evidence-v1", "run_id": run_id, "commit": commit,
        "manifest_sha256": consent.digest, "bundle_sha256": approved["bundle_sha256"],
        "reserved_attempts": used, "max_calls": consent.max_calls,
        "stop_recorded": stop is not None, "operations": results, "workflows": snapshots,
    }


def reconcile_split(consent, op, history, reservations, receipts):
    """Rebuild each authorized request from its immutable pack and earlier responses."""
    from app.agent.errors import WorkflowPolicyError
    from app.agent.evidence_live_decisions import WIRE_V18, event_references
    from app.agent.evidence_live_extract import (
        EXTRACTIONS,
        LOCAL_CITATIONS,
        extract_request,
        validate_extraction,
    )
    from app.agent.evidence_live_history import validate_finish
    from app.agent.evidence_live_split import STEPS, WIRE_V9, parse, request, summary

    stage, final = history.get(op["id"], (None, None))
    extraction = EXTRACTIONS.get(consent.public()["schema_version"])
    if stage and stage["live"]["config_version"] != (extraction or WIRE_V9):
        raise denied()
    previous, records, steps = [], [], []
    for index, key in enumerate(consent.operation_ids):
        reservation, receipt = reservations.get(key), receipts.get(key)
        entry = {"stage": STEPS[index], "reservation": reservation, "status": "NOT_STARTED"}
        steps.append(entry)
        if key not in reservations and key not in receipts:
            continue
        if not stage or len(previous) != index:
            raise denied()
        context, schema, system = (extract_request(stage["pack"], extraction) if extraction
                                   else request(stage["pack"], previous))
        if key in reservations:
            if (not exact(reservation, "operation_id ordinal reserved_at context_sha256")
                    or reservation["operation_id"] != key
                    or type(reservation["ordinal"]) is not int
                    or reservation["ordinal"] != index + 1
                    or reservation["context_sha256"] != digest(context)):
                raise denied()
            entry["status"] = "UNKNOWN_OUTCOME"
        if key not in receipts:
            if final:
                raise denied()
            continue
        if (not exact(receipt, "metadata response schema_digest prompt_digest")
                or receipt["schema_digest"] != digest(schema)
                or receipt["prompt_digest"] != digest(system)):
            raise denied()
        meta, raw = receipt["metadata"], receipt["response"]
        validate_finish(stage, {"live": meta, "status": "FAILED"})
        if (meta["attempt_ordinal"] != (reservation or {}).get("ordinal")
                or meta["response_digest"] != (digest(raw) if raw is not None else None)):
            raise denied()
        records.append(meta)
        entry.update(receipt_metadata=meta, schema_digest=digest(schema),
                     prompt_digest=digest(system))
        if raw is None:
            if meta["error_code"] != "AI_UNKNOWN_OUTCOME":
                entry["status"] = "FAILED"
            continue
        if not reservation or meta["error_code"] or not meta["returned_model"]:
            raise denied()
        try:
            previous.append(parse(raw))
        except WorkflowPolicyError:
            entry["status"] = "INVALID_OUTPUT"
        else:
            entry["status"] = "RECEIVED"
    if final:
        output = encode(dict(zip(STEPS, previous, strict=True))) if len(previous) == 3 else None
        if extraction and records:
            output = receipts[consent.operation_ids[0]]["response"]
        if (not records or final["live"] != summary(records, output)
                or (final["status"] in ("DRAFT", "EXTRACTED") and final["output"] != output)):
            raise denied()
        state = ("UNKNOWN_OUTCOME" if final["live"]["error_code"] == "AI_UNKNOWN_OUTCOME"
                 else final["status"])
    elif reservations:
        state = "UNKNOWN_OUTCOME"
    else:
        state = "PENDING_WITHOUT_RESERVATION" if stage else "NOT_STARTED"
    result = {**op, "status": state, "stages": steps}
    if extraction == WIRE_V18 and state == "EXTRACTED":
        sources = {k: v for source in context["sources"] for k, v in source.items()}
        result["step_quotes"], result["event_refs"] = event_references(parse(output), sources)
    elif extraction in LOCAL_CITATIONS and state == "EXTRACTED":
        result["step_quotes"] = validate_extraction(stage["pack"], output, extraction)
    return result
