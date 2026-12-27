"""Rebuild a bounded extractive summary from original successful trial turns."""
import json
import re

from app.agent.errors import WorkflowPolicyError
from app.agent.knowledge_policy import read_dimensions

SUMMARY_SOURCE = "trial-summary-v1"
IMPORTANT = re.compile(
    r"\d|decyz|zatwier|nie ustal|nie potwier|uzgod|ryzyk|zakres|ogranicz|cel|KPI|sponsor",
    re.IGNORECASE,
)


def encode(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def excerpts(history: list[dict], budget: int) -> str:
    """Prioritize reviews, opening need and recent evidence over coach prose."""
    candidates = []
    for number, turn in enumerate(history, 1):
        review = turn["review"]
        if review:
            candidates.append((0, -number, 0, "review:" + review["decision"],
                               (review.get("note") or "")[:500]))
        if turn.get("rejected"):
            # Avoid quoting a discarded change without its rejection in a compressed turn.
            for rejection in turn["rejected"]:
                candidates.append((0, -number, 0, "REJECT", encode(rejection)))
            continue
        for role, field in (("analyst", "message"), ("coach", "reply")):
            lines = [line.strip() for line in turn[field].splitlines()
                     if line.strip() and not line.startswith("#")]
            if not lines:
                lines = [turn[field]]
            for index, line in enumerate(lines):
                if role == "coach":
                    rank = 3 if index in (0, len(lines) - 1) else 6
                elif number == 1 and index == 0:
                    rank = 1
                elif index == 0 or IMPORTANT.search(line):
                    rank = 2
                else:
                    rank = 4
                candidates.append((rank, -number, index, role, line))

    result = {"covered_successful_turns": len(history),
              "kind": "partial quotes only, not confirmed decisions", "excerpts": []}
    remaining = budget - len(encode(result))
    selected = []
    seen = set()
    for rank, negative_number, index, role, line in sorted(candidates):
        if remaining < 32:
            break
        quote = line if len(line) <= 500 else line[:300] + " […] " + line[-180:]
        if (role, quote) in seen and rank != 0:
            continue
        entry = {"turn": -negative_number, "role": role, "quote": quote}
        cost = len(encode(entry)) + bool(selected)
        if cost <= remaining:
            remaining -= cost
            selected.append((-negative_number, role, index, entry))
            seen.add((role, quote))
    # Several rejections can share the same position in one turn.
    selected.sort(key=lambda item: item[:3])
    result["excerpts"] = [entry for *_, entry in selected]
    return encode(result)


def history_segments(history: list[dict], budget: int) -> list[tuple[str, str]]:
    """Keep an intact chronological suffix. Count JSON escaping and separators."""
    if not history:
        return []
    sizes = [len(encode(turn)) + 1 for turn in history]
    if 1 + sum(sizes) <= budget:
        return [("trial-history", encode(history))]

    start = len(history)
    size = 1
    reserve = 2400
    while start and size + sizes[start - 1] <= budget - reserve:
        size += sizes[start - 1]
        start -= 1
    recent = encode(history[start:]) if start < len(history) else ""
    summary = excerpts(history[:start], budget - len(recent))
    segments = [(SUMMARY_SOURCE, summary)]
    if recent:
        segments.append(("trial-history", recent))
    return segments


def area_of(entry: dict) -> str:
    if entry.get("area"):
        return entry["area"]
    standard = {"deadline", "scope", "metrics", "meetings", "team", "risks", "preference"}
    return "ANALYSIS" if entry["topic"] in standard else "LEGACY"


def register(events: list[dict]) -> dict:
    """Stable explicit identity; legacy events fall back to their first workflow version."""
    latest, identities = {}, {}
    for event in events:
        key = (area_of(event), event["topic"].casefold())
        entry_id = latest[key]["entry_id"] if key in latest else event.get(
            "entry_id", event["state_version"],
        )
        if (type(entry_id) is not int or entry_id < 1
                or event.get("entry_id", entry_id) != entry_id
                or identities.get(entry_id, key) != key):
            raise WorkflowPolicyError("Invalid register identity.")
        if key in latest and event["state_version"] <= latest[key]["state_version"]:
            raise WorkflowPolicyError("Invalid register revision.")
        identities[entry_id] = key
        latest[key] = {**event, "area": key[0], "entry_id": entry_id}
    return latest


def decision_context(events: list[dict]) -> str:
    active = {}
    for event in register(events).values():
        if event["status"] != "WITHDRAWN":
            entry = {
                key: event[key]
                for key in ("entry_id", "status", "text", "state_version", "category")
                if event.get(key) is not None
            }
            if "knowledge_policy" in event or "human_confirmation" in event:
                try:
                    dimensions = read_dimensions(event)
                    entry["knowledge_disposition"] = dimensions["disposition"]
                    if "human_confirmation" in event:
                        entry["epistemic_state"] = dimensions["epistemic_state"]
                except ValueError as exc:
                    raise WorkflowPolicyError("Invalid knowledge policy record.") from exc
            active.setdefault(event["area"], {})[event["topic"]] = entry
    return encode(active) if active else ""
