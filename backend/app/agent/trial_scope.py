"""Scope contributions from analyst-reviewed conversation cards."""
from typing import Literal

from app.agent.errors import WorkflowConflict, WorkflowPolicyError

ScopeField = Literal["purpose", "trigger", "outcome", "boundary", "roles"]
SCOPE_SOURCE_ID = "trial-scope-v1"
SCOPE_LABELS = {
    "purpose": "Cel analizy",
    "trigger": "Zdarzenie uruchamiające",
    "outcome": "Rezultat procesu",
    "boundary": "Granice procesu",
    "roles": "Role odpowiedzialne",
}
STATUS_LABELS = {
    "DRAFT": "Szkic", "CONFIRMED": "Potwierdzone",
    "REJECTED": "Odrzucone", "DEFERRED": "Odroczone",
}


def scope_summary(scope, limit=None):
    rows = []
    for field, label in SCOPE_LABELS.items():
        item = scope.get(field)
        if item:
            prefix = f"{label} · {STATUS_LABELS[item['status']]} · v{item['revision']}: "
            rows.append((prefix, item["text"]))
    if not rows:
        return ""
    if limit is None:
        return "\n".join(prefix + content for prefix, content in rows)
    per_field = (limit - len(rows) + 1) // len(rows)
    if per_field < max(len(prefix) for prefix, _ in rows) + 14:
        return ""
    lines = []
    for prefix, content in rows:
        width = per_field - len(prefix)
        excerpt = content if len(content) <= width else content[:width - 11] + " [fragment]"
        lines.append(prefix + excerpt)
    return "\n".join(lines)


def save_scope_proposal(domain, turns, data, stamp):
    if data["action"] != "APPROVE" or any(data.get(key) is not None for key in (
        "text", "status", "area", "topic", "target_id", "target_version", "category",
    )):
        raise WorkflowPolicyError("Choose only the scope field destination.")
    match = next(((turn, card) for turn in turns for card in turn.get("proposals", [])
                  if card["id"] == data["proposal_id"]), None)
    if match is None:
        raise WorkflowPolicyError("Unknown proposal.")
    turn, card = match
    if card["resolution"]:
        raise WorkflowConflict("Proposal already resolved.")
    target = data["scope"]
    field = target["field"]
    current = domain.snapshot["scope"].get(field)
    if target["expected_revision"] != (current["revision"] if current else 0):
        raise WorkflowConflict("Stale scope revision.")
    text = target["text"].strip()
    if current and text == current["text"]:
        raise WorkflowPolicyError("Scope text is unchanged.")
    if current and card["conflict"] and not target.get("conflict_resolved"):
        raise WorkflowPolicyError("Resolve the scope contradiction before saving.")
    item = domain.put_scope(field, text, target["expected_revision"])
    item["proposal_source"] = {"turn_id": turn["id"], "proposal_id": card["id"],
                               **({"source": card["source"]} if card.get("source") else {})}
    card["resolution"] = {
        **stamp, "action": "SAVE_SCOPE", "scope_field": field,
        "scope_revision": item["revision"],
        "conflict_resolved": target.get("conflict_resolved", False),
    }
