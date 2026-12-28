"""Application boundary for test-gated v2. Complete register, not retrieved context."""
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.knowledge_policy import (
    Action,
    Admission,
    Claim,
    Decision,
    Disposition,
    Operation,
    read_dimensions,
)
from app.agent.knowledge_v2 import (
    Relation,
    admit_metadata,
    compare_identity,
    evaluate_v2,
    identity_for_review,
    parse_assertion,
)
from app.agent.trial_memory import area_of, register
from app.agent.trial_proposals import save_entry


def _identity(item):
    if area_of(item) != "PROCESS":
        return None
    typed = identity_for_review(item["text"])
    if typed is None or item.get("category") not in (None, typed.category):
        return None
    return typed


def _inspect(snapshot, card, typed):
    """Return unique equivalent active entry or an explicit blocking reason."""
    events = snapshot.get("memory_events", [])
    active = register(events)
    equivalent, examined = [], []
    for item in active.values():
        if item["area"] == "ANALYSIS":
            continue
        relation = compare_identity(typed, _identity(item))
        if item["status"] == "WITHDRAWN":
            # Withdrawal text is empty; check all previous versions of that identity.
            previous = [e for e in events if area_of(e) == item["area"]
                        and e["topic"].casefold() == item["topic"].casefold()
                        and e["status"] != "WITHDRAWN"]
            if not previous or any(
                compare_identity(typed, _identity(e)) != Relation.INDEPENDENT
                for e in previous
            ):
                return None, examined, "IDENTITY_OR_CONFLICT_REVIEW"
            relation = Relation.INDEPENDENT
        examined.append({"entry_id": item["entry_id"], "revision": item["state_version"],
                         "relation": relation.value})
        if relation in (Relation.CONFLICT, Relation.UNKNOWN):
            return None, examined, "IDENTITY_OR_CONFLICT_REVIEW"
        if relation == Relation.EQUIVALENT:
            equivalent.append(item)
    for turn in snapshot.get("turns", []):
        for other in turn.get("proposals", []):
            if other["id"] == card["id"] or area_of(other) == "ANALYSIS":
                continue
            resolution = (other.get("resolution") or {}).get("action")
            if resolution in ("APPROVE", "AUTO_ADMIT", "AUTO_LINK", "SAVE_FINDING", "SAVE_SCOPE"):
                continue
            relation = compare_identity(typed, _identity(other))
            if relation != Relation.INDEPENDENT:
                return None, examined, "IDENTITY_OR_CONFLICT_REVIEW"
    if len(equivalent) > 1:
        return None, examined, "IDENTITY_OR_CONFLICT_REVIEW"
    return (equivalent[0] if equivalent else None), examined, None


def _claim(card, typed):
    return Claim("PROCESS", typed.topic, card["text"], card["category"], typed.modality)


def _association(ctx, op, prior, card, stamp, examined):
    metadata = prior.get("knowledge_policy")
    if not metadata or (metadata["project_id"], metadata["analysis_id"]) != (
        ctx.project_id, ctx.analysis_id,
    ):
        return None
    if (read_dimensions(prior)["disposition"] != "OPERATIONAL"
            or prior.get("restored_from")
            or metadata["source_ref"]["origin"] == "DOCUMENT"):
        return None
    e = op.evidence
    source = {"source_id": e.source_id, "version": e.version, "locator": e.locator,
              "origin": e.origin, "checksum": e.checksum or None}
    previous = prior.get("evidence_associations", [])
    if source == metadata["source_ref"] or any(x["source_ref"] == source for x in previous):
        return None
    result = evaluate_v2(ctx, op)
    if result.decision != Decision.ALLOW_NONDESTRUCTIVE:
        return None
    return [*previous, {
        "source_ref": source, "assertion_text": card["text"], "proposal_id": card["id"],
        "actor_type": "POLICY", "policy_version": result.policy_version,
        "profile": result.profile.value, "decision": result.decision.value,
        "reason_codes": [result.reason], "operation_id": stamp["operation_id"],
        "input_state_version": ctx.state_version, "entry_id": prior["entry_id"],
        "prior_version": prior["state_version"], "examined_entries": examined,
    }]


def apply_v2(snapshot, card, ctx, evidence, stamp):
    """Persist only a new typed declaration/uncertainty or non-destructive association."""
    typed = parse_assertion(card["text"])
    if (typed is None or card["area"] != "PROCESS" or card["category"] != typed.category
            or card.get("resolution") is not None
            or card.get("model_conflict") or card.get("activity_id") or card.get("activity")
            or stamp["state_version"] != ctx.state_version + 1):
        return False
    if card["status"] != ("OPEN" if typed.modality == "UNKNOWN" else typed.modality):
        return False
    events = snapshot.get("memory_events", [])
    if any(event["state_version"] > stamp["state_version"] for event in events):
        return False
    prior, examined, reason = _inspect(snapshot, card, typed)
    if reason:
        card["knowledge_review_reason"] = reason
        return False
    claim = _claim(card, typed)
    if prior:
        if (prior["state_version"] >= stamp["state_version"]
                or card.get("target_id", 0) not in (0, prior["entry_id"])
                or card.get("model_target_id", 0) not in (0, prior["entry_id"])
                or card.get("base_version", 0) not in (0, prior["state_version"])):
            return False
        if not prior.get("knowledge_policy") or not prior.get("category"):
            card["knowledge_review_reason"] = "EVIDENCE_ASSOCIATION_REVIEW"
            return False
        previous_typed = _identity(prior)
        target = Admission(_claim(prior, previous_typed), prior["entry_id"],
                           prior["state_version"], Disposition.OPERATIONAL,
                           ctx.project_id, ctx.analysis_id)
        op = Operation(Action.ATTACH_EVIDENCE, claim, evidence, target, target.revision)
        try:
            associations = _association(ctx, op, prior, card, stamp, examined)
        except (ValueError, KeyError, TypeError):
            associations = None
        if associations is None:
            card["knowledge_review_reason"] = "EVIDENCE_ASSOCIATION_REVIEW"
            return False
        data = {key: prior[key] for key in ("area", "topic", "text", "status", "category",
                                            "proposal_id", "source", "knowledge_policy")
                if key in prior}
        data["evidence_associations"] = associations
        action = "AUTO_LINK"
    else:
        if (card.get("target_id") or card.get("model_target_id") or card.get("previous")
                or card.get("base_version") or card.get("conflict")
                or ("PROCESS", typed.topic.casefold()) in register(events)):
            card["knowledge_review_reason"] = "IDENTITY_OR_CONFLICT_REVIEW"
            return False
        op = Operation(Action.ADMIT, claim, evidence)
        result = evaluate_v2(ctx, op)
        if result.decision != Decision.ALLOW_OPERATIONAL:
            card["knowledge_review_reason"] = result.reason
            return False
        metadata = admit_metadata(ctx, op, stamp["operation_id"])
        metadata["examined_entries"] = examined
        data = {"area": "PROCESS", "topic": typed.topic, "text": card["text"],
                "status": card["status"], "category": card["category"], "proposal_id": card["id"],
                "knowledge_policy": metadata,
                **({"source": card["source"]} if card.get("source") else {})}
        action = "AUTO_ADMIT"
    candidate = list(events)
    try:
        save_entry(candidate, data, {**stamp, "author": "POLICY"})
    except (WorkflowConflict, WorkflowPolicyError):
        card["knowledge_review_reason"] = "REGISTER_POLICY_REVIEW"
        return False
    snapshot["memory_events"] = candidate
    card["resolution"] = {
        **stamp, "author": "POLICY", "actor_type": "POLICY", "action": action,
        "selected_target_id": candidate[-1]["entry_id"],
        "policy_version": evaluate_v2(ctx, op).policy_version,
    }
    return True
