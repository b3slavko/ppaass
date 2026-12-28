"""Rebuild a bounded extractive summary from original successful trial turns."""
import json
import re

from app.agent.errors import WorkflowPolicyError
from app.agent.knowledge_policy import read_dimensions
from app.config import settings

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
    return _encode_entries(register(events).values())


def _encode_entries(entries) -> str:
    active = {}
    for event in entries:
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
                    if ("human_confirmation" in event
                            or event.get("knowledge_policy", {}).get("schema_version") == 2):
                        entry["epistemic_state"] = dimensions["epistemic_state"]
                    if event.get("knowledge_policy", {}).get("schema_version") == 2:
                        metadata = event["knowledge_policy"]
                        entry["freshness"] = ("UNKNOWN" if event.get("restored_from")
                                              or metadata["source_ref"]["origin"] == "DOCUMENT"
                                              else dimensions["freshness"])
                        entry["allowed_uses"] = metadata["allowed_uses"]
                except ValueError as exc:
                    raise WorkflowPolicyError("Invalid knowledge policy record.") from exc
            active.setdefault(event["area"], {})[event["topic"]] = entry
    return encode(active) if active else ""


def expanded_context(events):
    # A rollback stops new v2 admission, not the ability to read a larger register.
    return (settings.knowledge_policy_version in ("v2", "v3")
            or any(e.get("knowledge_policy", {}).get("schema_version") == 2 for e in events)
            or len(decision_context(events)) > 4000)


def project_context(events, query, revision, *, budget=4000):
    """Bound a task projection without truncating records or changing the source of truth."""
    entries = [e for e in register(events).values() if e["status"] != "WITHDRAWN"]
    by_id = {e["entry_id"]: e for e in entries}
    refs = {tuple(map(int, pair)) for pair in re.findall(
        r"(?<!\d)([1-9]\d{0,15})@([1-9]\d{0,15})(?!\d)", query,
    )}
    if any(identity not in by_id or by_id[identity]["state_version"] != version
           for identity, version in refs):
        raise WorkflowPolicyError("Referenced knowledge is missing or stale.")
    explicit = {identity for identity, _ in refs}
    words = set(re.findall(r"[^\W_]{3,}", query.casefold()))

    def relevance(entry):
        tokens = set(re.findall(r"[^\W_]{3,}", (entry["topic"]+" "+entry["text"]).casefold()))
        return len(words & tokens)

    mandatory = [entry for entry in entries if entry["entry_id"] in explicit
                 or entry["status"] == "DECISION"
                 or (entry["status"] in ("OPEN", "HYPOTHESIS") and relevance(entry))]
    mandatory.sort(key=lambda e: e["entry_id"])
    selected = list(mandatory)
    encoded = _encode_entries(selected)
    if len(encoded) > budget:
        raise WorkflowPolicyError("Mandatory knowledge exceeds the task context budget.")
    included = {e["entry_id"] for e in selected}
    rest = sorted((e for e in entries if e["entry_id"] not in included),
                  key=lambda e: (-relevance(e), -e["state_version"], e["entry_id"]))
    for entry in rest:
        candidate = _encode_entries([*selected, entry])
        if len(candidate) <= budget:
            selected.append(entry)
            encoded = candidate
    return encoded, {"total": len(entries), "selected": len(selected),
                     "omitted": len(entries)-len(selected), "source_revision": revision,
                     "reason": "BOUNDED_TASK_PROJECTION"}
