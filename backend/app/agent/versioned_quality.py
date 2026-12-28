"""Assessment, analyst dispositions and completion for v2 workflows."""
from copy import deepcopy

from app.agent.artifacts import COLLECTIONS, ArtifactSnapshot, now
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.quality import MandatoryRuleOutcome, QualityGateFacts
from app.agent.trial_memory import encode
from app.ai.gateway import AIError


def quality_context(snapshot):
    """Project scoped artifact text and exact references, without PDF contents."""
    rows = []
    refs = {}
    groups = [("SCOPE", snapshot["scope"].values())]
    groups += [(kind, snapshot.get(collection, []))
               for kind, (collection, _) in COLLECTIONS.items()]
    omitted = 0
    for kind, items in groups:
        for item in items:
            if item["status"] in {"REJECTED", "SUPERSEDED"}:
                continue
            row = {key: item[key] for key in (
                "id", "revision", "status", "text", "label", "role", "problem",
                "impact", "change", "expected_benefit", "activity_ids", "finding_ids",
            ) if key in item}
            row.update(kind=kind, source_id=item["id"], source_version=str(item["revision"]))
            if len(encode([*rows, row])) > 11000:
                omitted += 1
                continue
            rows.append(row)
            refs[(row["source_id"], row["source_version"])] = {
                "kind": kind, "id": item["id"], "revision": item["revision"],
            }
    return encode({"artifacts": rows, "omitted_artifacts": omitted}), refs


def write_gate(service, snapshot):
    current = snapshot["quality_assessment"]
    gate = service.quality_gate.project(QualityGateFacts(
        tuple(MandatoryRuleOutcome(r["rule_id"], r["status"]) for r in current["rule_outcomes"]),
        frozenset(f["finding_id"] for f in snapshot.get("quality_blockers", [])
                  if f["disposition"] == "CONFIRM"),
    ))
    snapshot["quality_gate"] = {
        "allowed": gate.allowed, "reason": gate.reason,
        "blocking_rule_ids": list(gate.blocking_rule_ids),
        "blocking_finding_ids": list(gate.blocking_finding_ids),
    }
    return gate


def apply_quality(service, context, workflow_id, version, operation_id, command, data=None):
    repo = service.repository
    record = service.get(workflow_id, context)
    payload = {"command": command, "expected_version": version, "data": data}
    replay = repo.replay_record(record, operation_id, payload)
    if replay is not None:
        return replay
    if record.state_version != version:
        raise WorkflowConflict()
    if record.status == "COMPLETED":
        raise WorkflowPolicyError("Completed analyses are read-only.")
    if record.snapshot.get("schema_version") != 2:
        raise WorkflowPolicyError("Quality review requires versioned artifacts.")
    if "evidence_first" in record.snapshot:
        from app.agent.evidence_first_service import _guard

        _guard()
    domain = ArtifactSnapshot(record.snapshot, context.analyst_id)
    snapshot = domain.snapshot
    if command == "quality_review":
        repo.session.rollback()
        failure = None
        try:
            result = service.quality_assessor.assess(snapshot).assessment
        except AIError as exc:
            failure = {"code": exc.code, "diagnostic": exc.diagnostic,
                       "invocation": exc.invocation, "state_version": version + 1, "at": now()}
            result = None
        record = service.get(workflow_id, context)
        if record.state_version != version:
            raise WorkflowConflict()
        if failure is not None:
            snapshot["quality_error"] = failure
            # Preserve the last assessment for audit, but never treat it as current
            # after an unsuccessful new review.
            previous_gate = snapshot.get("quality_gate", {})
            snapshot["quality_gate"] = {
                "allowed": False, "reason": "CURRENT_ASSESSMENT_REQUIRED",
                "blocking_rule_ids": previous_gate.get("blocking_rule_ids", []),
                "blocking_finding_ids": previous_gate.get("blocking_finding_ids", []),
            }
        elif not result:
            raise WorkflowPolicyError("Quality assessment unavailable.")
        else:
            domain.invalidate_quality()
            snapshot.pop("quality_error", None)
            snapshot["quality_assessment"] = {
                **deepcopy(result), "context_state_version": version,
                "assessed_state_version": version + 1,
            }
            write_gate(service, snapshot)
    else:
        assessment = snapshot.get("quality_assessment")
        if snapshot.get("quality_error") or not assessment or assessment.get("stale"):
            raise WorkflowPolicyError("CURRENT_ASSESSMENT_REQUIRED")
        if command == "quality_decision":
            decide_quality(snapshot, assessment, data, context.analyst_id, version + 1)
            write_gate(service, snapshot)
        elif command == "complete_v2":
            if "evidence_first" in record.snapshot:
                from app.agent.evidence_import import check_import_freshness

                check_import_freshness(service, record)
            gate = write_gate(service, snapshot)
            if not gate.allowed:
                raise WorkflowPolicyError(gate.reason)
            record.status = "COMPLETED"
            record.step = "QUALITY_GATE_PASSED"
            snapshot["next_action"] = {
                "action": "ANALYSIS_COMPLETED", "requires_analyst": False,
                "rationale": "Analyst completed the analysis after the current quality review.",
            }
        else:
            raise WorkflowPolicyError("Unknown quality command.")
    record.snapshot = snapshot
    return repo.save(record, version, operation_id, payload,
                     {"status": record.status, "next_version": version + 1})


def decide_quality(snapshot, assessment, data, analyst, new_version):
    if data["assessment_id"] != assessment["assessment_id"]:
        raise WorkflowConflict("Stale quality assessment.")
    blockers = snapshot.setdefault("quality_blockers", [])
    finding_id = data["finding_id"]
    active = next((f for f in blockers if f["finding_id"] == finding_id), None)
    candidate = next((f for f in assessment["findings"] if f["finding_id"] == finding_id), None)
    decision, reason = data["decision"], data["reason"].strip()
    if not reason:
        raise WorkflowPolicyError("Provide a reason for the quality decision.")
    if active and active["disposition"] != "CONFIRM":
        raise WorkflowConflict("Quality blocker already resolved.")
    if decision == "CONFIRM":
        if (active or not candidate or candidate.get("disposition")
                or candidate["severity"] != "BLOCKER"):
            raise WorkflowPolicyError("Only a pending blocker candidate can be confirmed.")
        active = {**deepcopy(candidate), "original_assessment_id": assessment["assessment_id"]}
        blockers.append(active)
    elif decision == "RESOLVE":
        if not active:
            raise WorkflowPolicyError("Select an active blocker to resolve.")
    elif decision != "DISMISS" or (not active and (
        not candidate or candidate.get("disposition")
    )):
        raise WorkflowPolicyError("Unknown or already decided quality finding.")

    audit = {"disposition": decision, "reason": reason, "decided_by": analyst,
             "decided_at": now(), "state_version": new_version,
             "assessment_id": assessment["assessment_id"]}
    snapshot.setdefault("quality_decisions", []).append({"finding_id": finding_id, **audit})
    if active:
        active.update(audit)
    if candidate:
        candidate.update(audit)
