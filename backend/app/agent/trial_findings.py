"""Bridge an analyst-reviewed process proposal to a formal finding draft."""
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.trial_memory import encode


def activity_context(snapshot):
    entries = []
    for item in sorted(snapshot["as_is"], key=lambda step: step["order"]):
        if item["status"] in {"REJECTED", "SUPERSEDED"}:
            continue
        entry = {"id": item["id"], "revision": item["revision"],
                 "label": item["label"][:120]}
        if len(encode([*entries, entry])) > 1500:
            break
        entries.append(entry)
    return encode(entries) if entries else ""


def save_trial_finding(service, project_id, domain, turns, data, stamp):
    for turn in turns:
        card = next((p for p in turn.get("proposals", []) if p["id"] == data["proposal_id"]), None)
        if card is not None:
            break
    else:
        raise WorkflowPolicyError("Unknown proposal.")
    if card["resolution"]:
        raise WorkflowConflict("Proposal already resolved.")
    if card.get("area") != "PROCESS" or card.get("category") != "PROBLEM":
        raise WorkflowPolicyError("Only a process problem can become a finding draft.")

    target = data["finding"]
    activity_id, revision = target["activity_id"], target["activity_revision"]
    domain.require_revision("AS_IS", activity_id, revision)
    hint = card.get("activity")
    if hint and hint["id"] == activity_id and hint["revision"] != revision:
        raise WorkflowConflict("Suggested activity changed. Request a fresh proposal.")

    source = service.resolve_artifact_source(project_id, target["source"], with_labels=True)
    kind = "BUSINESS_FINDING"
    item = domain.create(kind, {"problem": target["problem"].strip(),
                                "activity_ids": [activity_id]})
    item = domain.change_source(kind, item["id"], item["revision"], source=source)
    item["trial_origin"] = {"turn_id": turn["id"], "proposal_id": card["id"],
                            "activity_revision": revision}
    card["resolution"] = {**stamp, "action": "SAVE_FINDING", "finding_id": item["id"]}
