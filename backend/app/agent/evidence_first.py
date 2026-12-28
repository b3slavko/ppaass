"""V4 source catalogue and retrieval; no model calls or authoritative writes."""
import hashlib
import json
import re
from copy import deepcopy
from dataclasses import dataclass

from app.agent.errors import WorkflowPolicyError

MAX_ATTACHMENTS = 32
MAX_ATTACHMENT_EVENTS = 5000
MAX_FRAGMENTS = 5000
MAX_EXCERPTS = 12
MAX_EXCERPT_CHARS = 800
MAX_SOURCE_CHARS = 8000
MAX_CONTEXT_CHARS = 12000
MAX_SNAPSHOT_BYTES = 8 * 1024 * 1024
TASKS = {"AS_IS_DRAFT", "FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT"}


def fail():
    return WorkflowPolicyError("Invalid or oversized Evidence-First input.")


def encode(value):
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, UnicodeError) as exc:
        raise fail() from exc


def digest(value):
    try:
        return hashlib.sha256(encode(value).encode("utf-8")).hexdigest()
    except UnicodeError as exc:
        raise fail() from exc


def string(value, limit=4000, *, empty=False):
    if (not isinstance(value, str) or len(value) > limit or "\x00" in value
            or not (empty or value.strip())):
        raise fail()
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise fail() from exc
    return value


def integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise fail()
    return value


def checksum(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
        raise fail()
    return value


def scope(project, analysis):
    string(project, 128)
    string(analysis, 128)


def check_size(snapshot):
    try:
        if len(encode(snapshot).encode("utf-8")) > MAX_SNAPSHOT_BYTES:
            raise fail()
    except UnicodeError as exc:
        raise fail() from exc


def read_manifest(snapshot, project, analysis):
    scope(project, analysis)
    raw = snapshot.get("evidence_first", {
        "schema_version": 1, "project_id": project, "analysis_id": analysis,
        "attachments": [],
    })
    if (not isinstance(raw, dict)
            or not {"schema_version", "project_id", "analysis_id", "attachments"} <= raw.keys()
            or raw.keys() - {"schema_version", "project_id", "analysis_id", "attachments",
                             "run_events", "import_events", "review_events"}
            or type(raw["schema_version"]) is not int or raw["schema_version"] != 1
            or (raw["project_id"], raw["analysis_id"]) != (project, analysis)
            or not isinstance(raw["attachments"], list)):
        raise fail()
    previous = {}
    last_version = 0
    for event in raw["attachments"]:
        if (not isinstance(event, dict) or set(event) != {
            "document_id", "version_id", "checksum", "selected", "revision",
            "state_version", "actor", "at",
        }):
            raise fail()
        key = (string(event["document_id"], 128), string(event["version_id"], 128))
        checksum(event["checksum"])
        string(event["actor"], 128)
        string(event["at"], 64)
        version = integer(event["state_version"], 2)
        revision = integer(event["revision"], 1)
        old = previous.get(key)
        if (version <= last_version or type(event["selected"]) is not bool
                or revision != (old["revision"] + 1 if old else 1)
                or (old and (old["checksum"] != event["checksum"]
                             or old["selected"] == event["selected"]))
                or (not old and not event["selected"])):
            raise fail()
        previous[key] = event
        last_version = version
    if "run_events" in raw:
        from app.agent.evidence_synthesis import validate_runs

        validate_runs(raw["run_events"], project, analysis)
    if "import_events" in raw:
        from app.agent.evidence_import import validate_imports

        validate_imports(raw, project, analysis)
    if "review_events" in raw:
        from app.agent.evidence_review import validate_reviews

        validate_reviews(raw, project, analysis)
    return deepcopy(raw)


def active_attachments(manifest):
    latest = {(e["document_id"], e["version_id"]): e for e in manifest["attachments"]}
    return [latest[k] for k in sorted(latest) if latest[k]["selected"]]


def set_attachment(snapshot, project, analysis, ref, selected, stamp):
    """Trusted application caller must resolve immutable document before attaching."""
    data = read_manifest(snapshot, project, analysis)
    if (not isinstance(ref, dict) or set(ref) != {"document_id", "version_id", "checksum"}
            or type(selected) is not bool or not isinstance(stamp, dict)
            or set(stamp) != {"actor", "at", "state_version"}):
        raise fail()
    key = (string(ref["document_id"], 128), string(ref["version_id"], 128))
    checksum(ref["checksum"])
    old = next((e for e in reversed(data["attachments"])
                if (e["document_id"], e["version_id"]) == key), None)
    if old and old["checksum"] != ref["checksum"]:
        raise fail()
    if old and old["selected"] == selected:
        return snapshot
    if not old and not selected:
        raise fail()
    data["attachments"].append({
        **ref, **stamp, "selected": selected, "revision": old["revision"] + 1 if old else 1,
    })
    result = {**snapshot, "evidence_first": data}
    read_manifest(result, project, analysis)
    if (len(active_attachments(data)) > MAX_ATTACHMENTS
            or len(data["attachments"]) > MAX_ATTACHMENT_EVENTS):
        raise fail()
    check_size(result)
    return result


@dataclass(frozen=True)
class Fragment:
    project_id: str
    analysis_id: str
    kind: str
    source_id: str
    version: str
    number: int
    location: str
    text: str
    checksum: str | None = None
    current: bool = True
    attribution: str = "UNKNOWN"


def _descriptor(fragment, project, analysis):
    if (not isinstance(fragment, Fragment)
            or (fragment.project_id, fragment.analysis_id) != (project, analysis)
            or fragment.kind not in ("ANALYST_TURN", "DOCUMENT_FRAGMENT")
            or type(fragment.current) is not bool):
        raise fail()
    string(fragment.text, 4_000_000, empty=True)
    if fragment.kind == "DOCUMENT_FRAGMENT":
        checksum(fragment.checksum)
    elif fragment.checksum is not None:
        raise fail()
    return {
        "kind": fragment.kind, "source_id": string(fragment.source_id, 128),
        "version": string(fragment.version, 128), "number": integer(fragment.number, 1),
        "location": string(fragment.location, 256), "checksum": fragment.checksum,
        "context_digest": digest(fragment.text), "length": len(fragment.text),
        "current": fragment.current, "attribution": string(fragment.attribution, 128),
    }


def _tokens(text):
    return set(re.findall(r"\w+", text.casefold()))


def build_pack(project, analysis, revision, task, query, fragments, mandatory,
               *, unavailable=()):
    """Deterministic bounded lexical retrieval from already authorized fragments.

    Whole catalogue coverage is retained outside the bounded model context.
    Exact offsets are relative to extracted fragment text, not original file bytes.
    """
    scope(project, analysis)
    integer(revision, 1)
    string(query, 1000, empty=True)
    if task not in TASKS or not isinstance(mandatory, list):
        raise fail()
    if len(fragments) + len(unavailable) > MAX_FRAGMENTS:
        raise fail()
    descriptors, candidates, seen = [], [], set()
    words = _tokens(query)
    for fragment in fragments:
        ref = _descriptor(fragment, project, analysis)
        key = (ref["kind"], ref["source_id"], ref["version"], ref["number"])
        if key in seen:
            raise fail()
        seen.add(key)
        occurrence = "occ-" + digest([project, analysis, ref])
        ref["occurrence_id"] = occurrence
        descriptors.append(ref)
        if not fragment.current or not fragment.text.strip():
            continue
        # Exact adjacent slices, no normalization or inferred speaker changes.
        for offset in range(0, len(fragment.text), MAX_EXCERPT_CHARS):
            quote = fragment.text[offset:offset+MAX_EXCERPT_CHARS]
            if not quote.strip():
                continue
            score = len(words & _tokens(quote))
            excerpt = {**ref, "offset": offset, "excerpt_length": len(quote),
                       "text": quote, "selection_reason": "LEXICAL" if score else "STABLE_ORDER"}
            excerpt["excerpt_id"] = "ex-" + digest([occurrence, offset, quote])
            candidates.append((-score, key, offset, excerpt))
    unavailable = sorted(deepcopy(list(unavailable)), key=encode)
    descriptors.sort(key=lambda d: (d["kind"], d["source_id"], d["version"], d["number"]))
    selected, chars = [], 0
    context = {"trust": "UNTRUSTED_EVIDENCE", "task": task, "query": query,
               "mandatory": deepcopy(mandatory), "excerpts": selected,
               "coverage": {"semantic_complete": False, "omitted_units": len(descriptors),
                            "unavailable_units": len(unavailable)}}
    if len(encode(context)) > MAX_CONTEXT_CHARS:
        raise WorkflowPolicyError("Mandatory evidence context exceeds budget.")
    # Reserve space for final coverage counters.
    for _, _, _, excerpt in sorted(candidates):
        if len(selected) >= MAX_EXCERPTS:
            break
        if chars + len(excerpt["text"]) > MAX_SOURCE_CHARS:
            continue
        selected.append(excerpt)
        if len(encode(context)) > MAX_CONTEXT_CHARS - 128:
            selected.pop()
        else:
            chars += len(excerpt["text"])
    ranges = {}
    for excerpt in selected:
        ranges.setdefault(excerpt["occurrence_id"], []).append(
            [excerpt["offset"], excerpt["offset"] + excerpt["excerpt_length"]])
    omitted = []
    for ref in descriptors:
        cursor = 0
        for start, end in sorted(ranges.get(ref["occurrence_id"], [])):
            if start > cursor:
                omitted.append({"occurrence_id": ref["occurrence_id"],
                                "offset": cursor, "length": start-cursor})
            cursor = end
        if cursor < ref["length"]:
            omitted.append({"occurrence_id": ref["occurrence_id"],
                            "offset": cursor, "length": ref["length"]-cursor})
    coverage = {"semantic_complete": False,
                "omitted_units": len({r["occurrence_id"] for r in omitted}),
                "unavailable_units": len(unavailable) + sum(not d["current"] for d in descriptors),
                "selected_excerpts": len(selected), "source_units": len(descriptors)}
    context["coverage"] = coverage
    if len(encode(context)) > MAX_CONTEXT_CHARS:
        raise fail()
    pack = {"trust": "UNTRUSTED_EVIDENCE", "project_id": project, "analysis_id": analysis,
            "state_version": revision, "retrieval_version": "lexical-v1", "task": task,
            "catalogue_digest": digest([descriptors, unavailable]), "context": context,
            "excerpts": deepcopy(selected), "coverage": coverage, "catalogue": descriptors,
            "omitted": omitted, "unavailable": unavailable}
    return {**pack, "pack_id": "pack-" + digest(pack)}


def cite(pack, excerpt_id, offset, length):
    """Resolve a model locator only inside the immutable supplied pack."""
    string(excerpt_id, 128)
    integer(offset)
    integer(length, 1)
    if pack.get("pack_id") != "pack-" + digest({
        k: v for k, v in pack.items() if k != "pack_id"
    }):
        raise fail()
    matches = [e for e in pack["excerpts"] if e["excerpt_id"] == excerpt_id]
    if len(matches) != 1 or offset + length > len(matches[0]["text"]):
        raise fail()
    excerpt = matches[0]
    return {"pack_id": pack["pack_id"], "excerpt_id": excerpt_id,
            "occurrence_id": excerpt["occurrence_id"], "source_id": excerpt["source_id"],
            "version": excerpt["version"], "number": excerpt["number"],
            "offset": excerpt["offset"] + offset, "length": length,
            "quote": excerpt["text"][offset:offset+length], "support": "SOURCE_LINKED"}
