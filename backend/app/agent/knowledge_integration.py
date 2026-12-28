"""Apply the approved narrow B admission policy to existing trial snapshots.

No provider call, generic patch, or independent storage. Callers must hold the
scoped workflow and commit the returned snapshot with optimistic concurrency.
"""
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.knowledge_policy import (
    Action,
    Admission,
    Claim,
    Context,
    Decision,
    Disposition,
    Evidence,
    Operation,
    admission_metadata,
    evaluate,
    read_dimensions,
    routine_slot,
)
from app.agent.trial_memory import area_of, register
from app.agent.trial_proposals import save_entry
from app.config import settings


def routine_spans(text: str) -> list[tuple[int, str, str]]:
    """Only independent, complete allowlisted lines; never cherry-pick a mixed source."""
    spans, seen, offset = [], set(), 0
    for line in text.splitlines(keepends=True):
        value = line.strip()
        if value:
            slot = routine_slot(value)
            if slot is None or slot in seen:
                return []
            seen.add(slot)
            spans.append((offset + len(line) - len(line.lstrip()), value, slot))
        offset += len(line)
    return spans


def _uncertain_identity(snapshot, card, topic, *, exact_id=None):
    # Unknown process/legacy statements can contradict a routine fact indirectly.
    # Until a reviewed semantic resolver exists, do not guess their independence.
    for event in register(snapshot.get("memory_events", [])).values():
        if event["area"] == "ANALYSIS" or event["entry_id"] == exact_id:
            continue
        slot = routine_slot(event["text"])
        if (event["area"] == "LEGACY" or not slot or slot == topic
                or event["topic"].casefold() == topic.casefold()):
            return True
    for turn in snapshot.get("turns", []):
        for other in turn.get("proposals", []):
            if other["id"] == card["id"] or area_of(other) == "ANALYSIS":
                continue
            resolution = other.get("resolution") or {}
            if resolution.get("action") in (
                "APPROVE", "AUTO_ADMIT", "AUTO_LINK", "SAVE_FINDING", "SAVE_SCOPE",
            ):
                continue
            # Rejected statements and unresolved alternatives cannot be resurrected.
            slot = routine_slot(other["text"])
            if not slot or slot == topic:
                return True
    return False


def _exact_prior(events, card, topic):
    if card["area"] != "PROCESS" or card["category"] != "FACT" or card["status"] != "DECLARED":
        return None
    prior = register(events).get(("PROCESS", topic.casefold()))
    if (not prior or prior["status"] != "DECLARED" or prior.get("category") != "FACT"
            or prior["text"] != card["text"] or "knowledge_policy" not in prior
            or card.get("target_id", 0) not in (0, prior["entry_id"])
            or card.get("model_target_id", 0) not in (0, prior["entry_id"])
            or card.get("base_version", 0) not in (0, prior["state_version"])):
        return None
    if read_dimensions(prior)["disposition"] != "OPERATIONAL":
        return None
    return prior


def _attach_data(ctx, op, prior, stamp):
    """Preserve the original admission and append a separate scoped evidence decision."""
    metadata = prior["knowledge_policy"]
    if (metadata["project_id"], metadata["analysis_id"]) != (ctx.project_id, ctx.analysis_id):
        return None
    e = op.evidence
    source = {
        "source_id": e.source_id, "version": e.version, "locator": e.locator,
        "origin": e.origin, "checksum": e.checksum or None,
    }
    previous = prior.get("evidence_associations", [])
    if (source == prior["knowledge_policy"]["source_ref"]
            or any(item["source_ref"] == source for item in previous)):
        return None
    result = evaluate(ctx, op, profile=settings.knowledge_autonomy_profile)
    if result.decision != Decision.ALLOW_NONDESTRUCTIVE:
        return None
    return {
        "knowledge_policy": prior["knowledge_policy"],
        **({"source": prior["source"]} if prior.get("source") else {}),
        "evidence_associations": [*previous, {
            "source_ref": source, "actor_type": "POLICY",
            "policy_version": result.policy_version, "profile": result.profile.value,
            "decision": result.decision.value, "reason_codes": [result.reason],
            "operation_id": stamp["operation_id"], "input_state_version": ctx.state_version,
            "prior_version": prior["state_version"], "entry_id": prior["entry_id"],
        }],
    }


def apply_admission(snapshot: dict, card: dict, ctx: Context, evidence: Evidence,
                    stamp: dict) -> bool:
    """Append one policy event per eligible entry; leave exceptions open."""
    topic = routine_slot(card["text"])
    if (card.get("resolution") is not None or not topic
            or card.get("model_conflict") or card.get("activity_id") or card.get("activity")
            or stamp["state_version"] != ctx.state_version + 1):
        return False
    events = snapshot.get("memory_events", [])
    if any(event["state_version"] > stamp["state_version"] for event in events):
        return False
    try:
        prior = _exact_prior(events, card, topic)
    except ValueError:
        card["knowledge_review_reason"] = "INVALID_POLICY_METADATA"
        return False
    if not prior and (card.get("target_id") or card.get("model_target_id")
                      or card.get("previous") is not None or card.get("base_version") != 0
                      or card.get("conflict")):
        return False
    if prior and (prior["state_version"] >= stamp["state_version"]
                  or (card.get("conflict") and card.get("previous") is None)):
        return False
    if _uncertain_identity(snapshot, card, topic, exact_id=prior["entry_id"] if prior else None):
        card["knowledge_review_reason"] = "IDENTITY_OR_CONFLICT_REVIEW"
        return False
    claim = Claim(card["area"], topic, card["text"], card["category"], card["status"])
    if prior:
        target = Admission(claim, prior["entry_id"], prior["state_version"],
                           Disposition.OPERATIONAL, ctx.project_id, ctx.analysis_id)
        op = Operation(Action.ATTACH_EVIDENCE, claim, evidence, target, target.revision)
        extra = _attach_data(ctx, op, prior, stamp)
        if extra is None:
            card["knowledge_review_reason"] = "EVIDENCE_ASSOCIATION_REVIEW"
            return False
        action = "AUTO_LINK"
    else:
        op = Operation(Action.ADMIT, claim, evidence)
        result = evaluate(ctx, op, profile=settings.knowledge_autonomy_profile)
        if result.decision != Decision.ALLOW_OPERATIONAL:
            card["knowledge_review_reason"] = result.reason
            return False
        extra = {"knowledge_policy": admission_metadata(ctx, op, stamp["operation_id"]),
                 **({"source": card["source"]} if card.get("source") else {})}
        action = "AUTO_ADMIT"
    # The existing context budget and stable-entry allocator are authoritative.
    candidate_events = list(events)
    try:
        save_entry(candidate_events, {
            "area": claim.area, "topic": topic, "text": claim.text,
            "status": "DECLARED", "category": "FACT", "proposal_id": card["id"], **extra,
        }, {**stamp, "author": "POLICY"})
    except (WorkflowConflict, WorkflowPolicyError):
        card["knowledge_review_reason"] = "REGISTER_POLICY_REVIEW"
        return False
    snapshot["memory_events"] = candidate_events
    card["resolution"] = {
        **stamp, "author": "POLICY", "actor_type": "POLICY", "action": action,
        "selected_target_id": candidate_events[-1]["entry_id"],
        "policy_version": extra["knowledge_policy"]["policy_version"],
    }
    return True


def admit_turn(snapshot, turn, ctx, evidence_for, stamp):
    """Use one common path for conversations and resolved uploaded sources."""
    if settings.knowledge_policy_version in ("v2", "v3"):
        from app.agent.knowledge_v2_integration import apply_v2

        apply = apply_v2
    else:
        apply = apply_admission
    count = 0
    for card in turn.get("proposals", []):
        evidence = evidence_for(card)
        if evidence is not None and apply(snapshot, card, ctx, evidence, stamp):
            count += 1
    return count
