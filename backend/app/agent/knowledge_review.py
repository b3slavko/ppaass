"""Local, revision-bound analyst review; no model interpretation is authority."""
import re

from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.knowledge_integration import routine_spans
from app.agent.knowledge_policy import read_dimensions, routine_slot
from app.agent.knowledge_v2 import Relation, compare_identity, identity_for_review, source_spans
from app.agent.trial_memory import area_of, register
from app.agent.trial_proposals import save_entry
from app.documents.errors import DocumentPipelineError
from app.documents.uploads import UploadedDocuments

_CONFIRM_PREFIX = re.compile(r"Potwierdzam ustaleni(?:e|a)\s*:", re.IGNORECASE)
_CONFIRM = re.compile(
    r"Potwierdzam ustaleni(e|a):\s*([1-9][0-9]{0,15}@[1-9][0-9]{0,15}"
    r"(?:\s*,\s*[1-9][0-9]{0,15}@[1-9][0-9]{0,15}){0,3})",
    re.IGNORECASE,
)


def parse_confirmation(message: str) -> list[tuple[int, int]] | None:
    """Explicit displayed entry@workflow-version only; generic assent is not authority."""
    text = message.strip()
    if not _CONFIRM_PREFIX.match(text):
        return None
    match = _CONFIRM.fullmatch(text)
    if not match:
        raise WorkflowPolicyError("Use: Potwierdzam ustalenie: entry_id@version.")
    refs = [tuple(map(int, item.strip().split("@"))) for item in match[2].split(",")]
    if (len({entry for entry, _ in refs}) != len(refs)
            or (match[1].casefold() == "e") != (len(refs) == 1)):
        raise WorkflowPolicyError("Select distinct entries and use singular or plural correctly.")
    return refs


def _has_pending_conflict(snapshot, entry):
    slot = routine_slot(entry["text"])
    v2 = entry.get("knowledge_policy", {}).get("schema_version") == 2
    typed = identity_for_review(entry["text"]) if v2 else None
    if v2:
        for other in register(snapshot.get("memory_events", [])).values():
            if (other["entry_id"] == entry["entry_id"] or other["status"] == "WITHDRAWN"
                    or other["area"] == "ANALYSIS"):
                continue
            relation = compare_identity(typed, identity_for_review(other["text"]))
            if relation != Relation.INDEPENDENT:
                return True
    for turn in snapshot.get("turns", []):
        for card in turn.get("proposals", []):
            if card.get("resolution") or area_of(card) == "ANALYSIS":
                continue
            if v2:
                relation = compare_identity(typed, identity_for_review(card["text"]))
                if relation != Relation.INDEPENDENT:
                    return True
            else:
                other_slot = routine_slot(card["text"])
                if other_slot is None or other_slot == slot:
                    return True
    return False


def confirm_entries(snapshot, refs, stamp, turn_id, *, project_id, analysis_id, source_current):
    """Validate the entire explicit low-risk selection before appending any event."""
    if not 1 <= len(refs) <= 4 or len({entry for entry, _ in refs}) != len(refs):
        raise WorkflowPolicyError("Select one to four distinct entries.")
    events = snapshot.get("memory_events", [])
    current = {e["entry_id"]: e for e in register(events).values()}
    selected = []
    for identity, version in refs:
        entry = current.get(identity)
        if not entry or entry["state_version"] != version:
            raise WorkflowConflict("Selected knowledge entry is missing or superseded.")
        metadata = entry.get("knowledge_policy")
        if (entry["status"] != "DECLARED" or entry.get("category") != "FACT"
                or entry["area"] != "PROCESS" or not metadata
                or (metadata.get("schema_version") != 2 and routine_slot(entry["text"]) is None)
                or _has_pending_conflict(snapshot, entry)):
            raise WorkflowPolicyError("Review disputed or non-operational entries explicitly.")
        try:
            dimensions = read_dimensions(entry)
        except ValueError as exc:
            raise WorkflowPolicyError("Invalid knowledge policy record.") from exc
        if (dimensions["disposition"] != "OPERATIONAL"
                or (metadata["project_id"], metadata["analysis_id"]) != (project_id, analysis_id)
                or not source_current(entry)):
            raise WorkflowPolicyError("The admission source needs review before confirmation.")
        selected.append(entry)

    candidate_events = list(events)
    for entry in selected:
        save_entry(candidate_events, {
            "area": entry["area"], "topic": entry["topic"], "text": entry["text"],
            "status": "CONFIRMED", "category": entry["category"],
            **({"source": entry["source"]} if entry.get("source") else {}),
            **({"evidence_associations": entry["evidence_associations"]}
               if entry.get("evidence_associations") else {}),
            "human_confirmation": {
                "actor_type": "HUMAN", "actor_ref": stamp["author"], "turn_id": turn_id,
                "entry_id": entry["entry_id"], "confirmed_version": entry["state_version"],
                "source_ref": entry["knowledge_policy"]["source_ref"],
                "policy_version": entry["knowledge_policy"]["policy_version"],
                "epistemic_state": "DECLARED",
            },
        }, stamp)
    snapshot["memory_events"] = candidate_events
    return len(selected)


def confirmation_source_current(repo, snapshot, project_id, entry, *, workflow_id):
    """Recheck the original pinned source without dispatching or changing evidence."""
    ref = entry["knowledge_policy"]["source_ref"]
    text = entry["text"]
    v2 = entry["knowledge_policy"].get("schema_version") == 2

    def spans_for(source):
        if v2:
            return [(s.offset, s.text, s.assertion.topic) for s in source_spans(source)]
        return routine_spans(source)

    if ref["origin"] == "ANALYST":
        for turn in snapshot.get("turns", []):
            if (turn["id"] != ref["source_id"]
                    or str(turn["state_version"]) != ref["version"]
                    or turn.get("source_review") or turn.get("error_code")):
                continue
            spans = spans_for(turn["message"])
            return any(value == text and ref["locator"] == (
                "message" if len(spans) == 1 else f"message:{offset}:{len(value)}"
            ) for offset, value, _ in spans)
        return False

    source = entry.get("source")
    if not source or (source.get("document_id"), source.get("version_id"),
                      source.get("checksum_sha256")) != (
        ref["source_id"], ref["version"], ref["checksum"],
    ):
        return False
    documents = UploadedDocuments.from_config(repo.session)
    try:
        document, version, extracted = documents.read_version(
            project_id, ref["source_id"], ref["version"], workflow_id=workflow_id,
        )
    except DocumentPipelineError:
        return False
    locked = documents.repository.get_by_source(project_id, document.source_key)
    if locked is None or locked.id != document.id:
        return False
    versions = documents.repository.list_versions(document.id)
    if (not versions or versions[-1].id != version.id
            or version.checksum_sha256 != ref["checksum"]
            or extracted.status != "SUCCEEDED"
            or not 1 <= source["number"] <= len(extracted.fragments)):
        return False
    fragment = extracted.fragments[source["number"] - 1]
    if v2:
        # Source confirmation uses the exact original complete line and current version.
        offset = source["offset"]
        line_start = fragment.text.rfind("\n", 0, offset) + 1
        line_end = fragment.text.find("\n", offset)
        line = fragment.text[line_start:line_end if line_end >= 0 else None]
        return (fragment.location == source["location"] and line.strip() == text
                and offset == line_start + len(line)-len(line.lstrip())
                and identity_for_review(text) is not None
                and ref["locator"] == f"{source['number']}:{fragment.location}:{offset}")
    return fragment.location == source["location"] and any(
        offset == source["offset"] and value == text
        and ref["locator"] == f"{source['number']}:{fragment.location}:{offset}"
        for offset, value, _ in routine_spans(fragment.text)
    )


_UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
_DEFER_PREFIX = re.compile(r"Odłóż propozycj(?:ę|e)\s*:", re.IGNORECASE)
_DEFER = re.compile(
    rf"Odłóż propozycj(ę|e):\s*({_UUID}@[1-9][0-9]{{0,15}}"
    rf"(?:\s*,\s*{_UUID}@[1-9][0-9]{{0,15}}){{0,3}})",
    re.IGNORECASE,
)


def parse_deferral(message: str) -> list[tuple[str, int]] | None:
    text = message.strip()
    if not _DEFER_PREFIX.match(text):
        return None
    match = _DEFER.fullmatch(text)
    if not match:
        raise WorkflowPolicyError("Select exact proposal IDs and turn versions.")
    refs = []
    for item in match[2].split(","):
        identity, version = item.strip().split("@")
        refs.append((identity.lower(), int(version)))
    if (len({identity for identity, _ in refs}) != len(refs)
            or (match[1].casefold() == "ę") != (len(refs) == 1)):
        raise WorkflowPolicyError("Select distinct proposals and use singular or plural correctly.")
    return refs


def defer_proposals(snapshot, refs, stamp, turn_id):
    """Defer a selected batch without accepting, rejecting or deleting any candidate."""
    if not 1 <= len(refs) <= 4 or len({identity for identity, _ in refs}) != len(refs):
        raise WorkflowPolicyError("Select one to four distinct proposals.")
    cards = {card["id"]: (turn["state_version"], card)
             for turn in snapshot.get("turns", []) for card in turn.get("proposals", [])}
    selected = []
    for identity, version in refs:
        target = cards.get(identity)
        if (not target or target[0] != version or target[1].get("resolution")
                or (target[1].get("knowledge_review") or {}).get("disposition") == "DEFERRED"):
            raise WorkflowConflict("Proposal is missing, superseded or already deferred.")
        selected.append(target[1])
    for card in selected:
        card["knowledge_review"] = {
            **stamp, "turn_id": turn_id, "actor_type": "HUMAN", "disposition": "DEFERRED",
        }
    return len(selected)
