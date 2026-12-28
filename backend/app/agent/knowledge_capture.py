"""Capture-only kernel; trusted caller resolves source and authorizes workflow.

No provider calls, database writes, register mutation or authority promotion.
The caller commits the returned snapshot using WorkflowRepository.save/CAS.
"""
import hashlib
import json
import re
from copy import deepcopy
from dataclasses import asdict, dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.knowledge_policy import Context
from app.agent.knowledge_relations import relation_record

MAX_OBSERVATIONS = 1000
MAX_EVENTS = 5000
MAX_RELATIONS = 2000
MAX_SNAPSHOT_BYTES = 8 * 1024 * 1024
SCHEMA = 1
VERSION = "knowledge-capture-v1"
WARNINGS = {
    "PROPOSAL_LIMIT_EXCEEDED", "INVALID_PROPOSAL_SCHEMA", "INVALID_TARGET",
    "INVALID_ACTIVITY_TARGET", "DUPLICATE_TOPIC", "SOURCE_CONTEXT_OMITTED",
    "SOURCE_CARD_LIMIT", "KNOWLEDGE_SOURCE_COVERAGE_REVIEW", "EXTRACTION_FAILED",
    "INVALID_SOURCE_PROPOSAL", "INVALID_SOURCE_QUOTE", "CAPTURE_SOURCE_UNRESOLVED",
}
CATEGORIES = {"FACT", "RULE", "NEED", "PROBLEM", "CONSTRAINT", "DECISION", "QUESTION"}
STATUSES = {"DECLARED", "OPEN", "HYPOTHESIS", "CONFIRMED", "DECISION"}


@dataclass(frozen=True)
class Source:
    project_id: str
    analysis_id: str
    source_id: str
    version: str
    kind: str
    text: str
    fragment: str = "message"
    offset: int = 0
    checksum: str = ""
    actor_ref: str = ""
    resolved: bool = True
    current: bool = True


@dataclass(frozen=True)
class Candidate:
    proposal_id: str
    topic: str
    text: str
    area: str
    category: str
    status: str


def _fail():
    return WorkflowPolicyError("Invalid knowledge capture record or input.")


def _string(value, maximum=4000, *, empty=False):
    if not isinstance(value, str) or len(value) > maximum or "\x00" in value:
        return False
    if not empty and not value.strip():
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    return True


def _integer(value, minimum=0):
    return type(value) is int and value >= minimum


def _encoded(value):
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, UnicodeError) as exc:
        raise _fail() from exc


def _digest(value):
    return hashlib.sha256(_encoded(value)).hexdigest()


def _hex(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _scope(ctx: Context, stamp):
    if (ctx.authorized is not True or ctx.completed is not False
            or not _string(ctx.project_id, 128) or not _string(ctx.analysis_id, 128)
            or not _integer(ctx.state_version, 1)
            or type(ctx.expected_version) is not int
            or ctx.state_version != ctx.expected_version
            or not isinstance(stamp, dict) or set(stamp) != {"state_version", "operation_id", "at"}
            or not _integer(stamp.get("state_version"), 2)
            or stamp["state_version"] != ctx.state_version + 1
            or not _string(stamp.get("operation_id"), 128)
            or not _string(stamp.get("at"), 64)):
        raise _fail()


def _validate_source(ctx, source):
    if (not isinstance(source, Source)
            or (source.project_id, source.analysis_id) != (ctx.project_id, ctx.analysis_id)
            or source.kind not in ("ANALYST_TURN", "DOCUMENT_VERSION")
            or not all(_string(s, 256) for s in (
                source.source_id, source.version, source.fragment, source.actor_ref))
            or not _integer(source.offset)
            or not _string(source.text, 4000, empty=True)
            or type(source.resolved) is not bool or type(source.current) is not bool
            or (not source.resolved and (source.text or source.offset))
            or (source.kind == "DOCUMENT_VERSION" and not _hex(source.checksum))
            or (source.kind == "ANALYST_TURN" and (source.checksum or source.offset != 0))):
        raise _fail()


def _validate_candidate(card):
    if (not isinstance(card, Candidate) or not _string(card.proposal_id, 128)
            or not _string(card.topic, 80) or card.topic.casefold() == "analyst_memory"
            or any(ord(char) < 32 or ord(char) == 127 for char in card.topic)
            or not _string(card.text, 500)
            or card.area not in ("ANALYSIS", "PROCESS")
            or not isinstance(card.category, str) or card.category not in CATEGORIES
            or not isinstance(card.status, str) or card.status not in STATUSES):
        raise _fail()


class _Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)


class _SourceRef(_Strict):
    kind: Literal["ANALYST_TURN", "DOCUMENT_VERSION"]
    source_id: str
    version: str
    fragment: str
    actor_ref: str
    context_offset: int = Field(ge=0)
    context_length: int = Field(ge=0, le=4000)
    context_digest: str | None
    offset: int | None
    length: int | None
    checksum: str | None


class _Event(_Strict):
    observation_id: str
    revision: int = Field(ge=1)
    prior_revision: int = Field(ge=0)
    event_kind: Literal["CAPTURE", "INVALIDATE"]
    project_id: str
    analysis_id: str
    operation_id: str
    state_version: int = Field(ge=2)
    at: str
    actor: Literal["POLICY"]
    policy_version: Literal["knowledge-capture-v1"]
    proposal_id: str
    topic: str
    proposed_text: str
    area: Literal["ANALYSIS", "PROCESS"]
    category: Literal["FACT", "RULE", "NEED", "PROBLEM", "CONSTRAINT", "DECISION", "QUESTION"]
    proposed_status: Literal["DECLARED", "OPEN", "HYPOTHESIS", "CONFIRMED", "DECISION"]
    source: _SourceRef
    coverage_ref: str
    evidence_state: Literal["EXACT_SPAN", "SOURCE_PRESENT", "UNSUPPORTED_INTERPRETATION",
                            "UNRESOLVED_SOURCE"]
    disposition: Literal["RECORDED", "QUARANTINED"]
    freshness: Literal["CURRENT_SOURCE", "SUPERSEDED_SOURCE", "UNKNOWN"]
    allowed_uses: list[Literal["AUDIT_ONLY", "INVESTIGATIVE_CONTEXT"]]
    reason_codes: list[str]


class _Coverage(_Strict):
    coverage_id: str
    unit_index: int = Field(default=0, ge=0, le=11)
    document_latest: str | None = None
    source: _SourceRef
    operation_id: str
    state_version: int = Field(ge=2)
    expected_units: int = Field(ge=0)
    processed_units: int = Field(ge=0)
    candidate_count: int = Field(ge=0, le=4)
    exact_matches: int = Field(ge=0, le=4)
    warnings: list[str]
    status: Literal["PARTIAL", "FAILED", "REVIEWED"]
    semantic_complete: Literal[False]


class _Operation(_Strict):
    fingerprint: str
    state_version: int = Field(ge=2)
    kind: Literal["CAPTURE", "INVALIDATE"]


class _Capture(_Strict):
    schema_version: Literal[1]
    project_id: str
    analysis_id: str
    events: list[_Event]
    relations: list[dict]
    coverage: list[_Coverage]
    proposal_links: dict[str, str]
    operations: dict[str, _Operation]


def _blank(project_id, analysis_id):
    return {"schema_version": SCHEMA, "project_id": project_id, "analysis_id": analysis_id,
            "events": [], "relations": [], "coverage": [], "proposal_links": {}, "operations": {}}


def _source_ref(source, offset=None, length=None):
    return {"kind": source.kind, "source_id": source.source_id, "version": source.version,
            "fragment": source.fragment, "actor_ref": source.actor_ref,
            "context_offset": source.offset, "context_length": len(source.text),
            "context_digest": _digest(source.text) if source.resolved else None,
            "offset": offset, "length": length, "checksum": source.checksum or None}


def _validate_ref(ref):
    if (not all(_string(ref[k], 256) for k in ("source_id", "version", "fragment", "actor_ref"))
            or (ref["kind"] == "DOCUMENT_VERSION" and not _hex(ref["checksum"]))
            or (ref["kind"] == "ANALYST_TURN"
                and (ref["checksum"] is not None or ref["context_offset"] != 0))
            or (ref["context_digest"] is not None and not _hex(ref["context_digest"]))
            or (ref["context_digest"] is None
                and (ref["context_length"] or ref["context_offset"]))
            or ((ref["offset"] is None) != (ref["length"] is None))
            or (ref["offset"] is not None and (
                ref["context_digest"] is None
                or ref["offset"] < ref["context_offset"] or ref["length"] < 1
                or ref["offset"] + ref["length"] >
                ref["context_offset"] + ref["context_length"]))):
        raise _fail()


def _identity(event):
    return "obs-" + _digest({key: event[key] for key in (
        "project_id", "analysis_id", "source", "topic", "proposed_text",
        "area", "category", "proposed_status",
    )})


def _coverage_id(project_id, analysis_id, operation_id, index=0):
    data = {"project_id": project_id, "analysis_id": analysis_id,
            "operation_id": operation_id}
    if index:
        data["unit_index"] = index
    return "cov-" + _digest(data)


def read_capture(snapshot, project_id, analysis_id):
    """Validate persisted v1 capture-only data; legacy snapshots have no observations.

    Relations are advisory and revision-pinned. Unknown promotion events still
    fail closed. No authority is inferred from old cards.
    """
    if not _string(project_id, 128) or not _string(analysis_id, 128):
        raise _fail()
    if "knowledge_capture" not in snapshot:
        return {}
    raw = snapshot["knowledge_capture"]
    if not isinstance(raw, dict) or type(raw.get("schema_version")) is not int:
        raise _fail()
    try:
        data = _Capture.model_validate(raw).model_dump()
    except ValidationError as exc:
        raise _fail() from exc
    if (data["project_id"], data["analysis_id"]) != (project_id, analysis_id):
        raise _fail()
    operations = data["operations"]
    if any(not _string(key, 128) or not _hex(op["fingerprint"])
           for key, op in operations.items()):
        raise _fail()
    coverage = {}
    for item in data["coverage"]:
        ref = item["source"]
        _validate_ref(ref)
        op = operations.get(item["operation_id"])
        if (item["coverage_id"] in coverage or not op or op["kind"] != "CAPTURE"
                or op["state_version"] != item["state_version"]
                or item["coverage_id"] != _coverage_id(
                    project_id, analysis_id, item["operation_id"], item["unit_index"])
                or (item["document_latest"] is not None and (
                    ref["kind"] != "DOCUMENT_VERSION"
                    or not _string(item["document_latest"], 256)))
                or item["processed_units"] > item["expected_units"]
                or item["exact_matches"] > item["candidate_count"]
                or any(w not in WARNINGS | {"OTHER_WARNING"} for w in item["warnings"])
                or (item["status"] == "REVIEWED" and (
                    item["warnings"] or item["processed_units"] != item["expected_units"]))
                or (item["status"] == "FAILED" and (
                    item["candidate_count"] or item["processed_units"]))):
            raise _fail()
        coverage[item["coverage_id"]] = item
    latest, history = {}, {}
    for event in data["events"]:
        ident = event["observation_id"]
        old = latest.get(ident)
        op = operations.get(event["operation_id"])
        source = event["source"]
        _validate_ref(source)
        _validate_candidate(Candidate(event["proposal_id"], event["topic"], event["proposed_text"],
                                      event["area"], event["category"], event["proposed_status"]))
        if ((event["project_id"], event["analysis_id"]) != (project_id, analysis_id)
                or ident != _identity(event)
                or not _string(event["at"], 64) or not op
                or op["state_version"] != event["state_version"]
                or event["coverage_ref"] not in coverage
                or any(source[k] != coverage[event["coverage_ref"]]["source"][k]
                       for k in source.keys() - {"offset", "length"})
                or event["allowed_uses"] not in (
                    ["AUDIT_ONLY"], ["AUDIT_ONLY", "INVESTIGATIVE_CONTEXT"])
                or event["reason_codes"] not in (
                    ["EXACT_CONTEXT_ONLY"], ["EMBEDDED_OR_RESERVED"],
                    ["AMBIGUOUS_OCCURRENCE"], ["INTERPRETATION_UNVERIFIED"],
                    ["SOURCE_UNRESOLVED"], ["SOURCE_STALE"])
                or (event["evidence_state"] == "EXACT_SPAN") != (source["offset"] is not None)
                or (event["evidence_state"] == "UNRESOLVED_SOURCE")
                != (source["context_digest"] is None)
                or (source["length"] is not None
                    and source["length"] != len(event["proposed_text"]))
                or (event["disposition"] == "RECORDED") != (
                    event["allowed_uses"] == ["AUDIT_ONLY", "INVESTIGATIVE_CONTEXT"])
                or (event["disposition"] == "RECORDED" and (
                    event["evidence_state"] != "EXACT_SPAN"
                    or event["freshness"] != "CURRENT_SOURCE"
                    or source["offset"] != source["context_offset"]
                    or source["length"] != source["context_length"]
                    or event["area"] != "PROCESS"
                    or event["category"] not in ("FACT", "QUESTION", "PROBLEM", "NEED")
                    or event["proposed_status"] not in ("DECLARED", "OPEN", "HYPOTHESIS")))):
            raise _fail()
        if old is None:
            if (event["event_kind"] != "CAPTURE" or event["revision"] != 1
                    or event["prior_revision"] != 0 or op["kind"] != "CAPTURE"
                    or coverage[event["coverage_ref"]]["operation_id"] != event["operation_id"]):
                raise _fail()
        else:
            changed = {"revision", "prior_revision", "event_kind", "operation_id",
                       "state_version", "at", "freshness", "disposition",
                       "allowed_uses", "reason_codes"}
            if (event["event_kind"] != "INVALIDATE"
                    or (op["kind"] != "INVALIDATE" and not (
                        source["kind"] == "DOCUMENT_VERSION"
                        and any(c["operation_id"] == event["operation_id"]
                                and c["source"]["kind"] == "DOCUMENT_VERSION"
                                and c["source"]["source_id"] == source["source_id"]
                                and c["document_latest"] is not None
                                and c["document_latest"] != source["version"]
                                for c in coverage.values())
                    ))
                    or event["revision"] != old["revision"] + 1
                    or event["prior_revision"] != old["revision"]
                    or event["state_version"] <= old["state_version"]
                    or event["freshness"] != "SUPERSEDED_SOURCE"
                    or event["disposition"] != "QUARANTINED"
                    or event["reason_codes"] != ["SOURCE_STALE"]
                    or any(event[key] != old[key] for key in event.keys() - changed)):
                raise _fail()
        latest[ident] = event
        history[ident, event["revision"]] = event
    relation_ids = set()
    for relation in data["relations"]:
        try:
            left = history[relation["left_id"], relation["left_revision"]]
            right = history[relation["right_id"], relation["right_revision"]]
            stamp = {k: relation[k] for k in ("at", "operation_id", "state_version")}
            op = operations[stamp["operation_id"]]
            valid = (type(relation["left_revision"]) is int
                     and type(relation["right_revision"]) is int
                     and type(relation["state_version"]) is int
                     and relation == relation_record(left, right, stamp)
                     and op["kind"] == "CAPTURE"
                     and op["state_version"] == stamp["state_version"]
                     and max(left["state_version"], right["state_version"])
                     == stamp["state_version"]
                     and relation["relation_id"] not in relation_ids)
        except (KeyError, TypeError, ValueError):
            valid = False
        if not valid:
            raise _fail()
        relation_ids.add(relation["relation_id"])
    links = data["proposal_links"]
    if (any(not _string(key, 128) or value not in latest for key, value in links.items())
            or any(links.get(event["proposal_id"]) != ident for ident, event in latest.items())):
        raise _fail()
    return latest


def _prepare(snapshot, ctx, stamp, fingerprint):
    _scope(ctx, stamp)
    latest = read_capture(snapshot, ctx.project_id, ctx.analysis_id)
    data = snapshot.get("knowledge_capture", _blank(ctx.project_id, ctx.analysis_id))
    previous = data["operations"].get(stamp["operation_id"])
    if previous:
        if (previous["fingerprint"] != fingerprint
                or previous["state_version"] != stamp["state_version"]):
            raise WorkflowConflict("Capture operation ID reused with different input.")
        # Repository replay is responsible for historical snapshots. Do not silently
        # replay an old kernel command against a later capture revision.
        if any(op["state_version"] > stamp["state_version"]
               for op in data["operations"].values()):
            raise WorkflowConflict("Capture replay requires the original workflow revision.")
        return data, latest, True
    if any(op["state_version"] >= stamp["state_version"]
           for op in data["operations"].values()):
        raise WorkflowConflict("Capture revision changed.")
    return deepcopy(data), latest, False


def check_snapshot_size(snapshot):
    if len(_encoded(snapshot)) > MAX_SNAPSHOT_BYTES:
        raise WorkflowPolicyError("Knowledge snapshot capacity exceeded.")


def _finish(snapshot, data, ctx, stamp, fingerprint, kind):
    data["operations"][stamp["operation_id"]] = {
        "fingerprint": fingerprint, "state_version": stamp["state_version"], "kind": kind,
    }
    result = {**snapshot, "knowledge_capture": data}
    latest = read_capture(result, ctx.project_id, ctx.analysis_id)
    if (len(latest) > MAX_OBSERVATIONS or len(data["events"]) > MAX_EVENTS
            or len(data["relations"]) > MAX_RELATIONS or len(data["coverage"]) > MAX_EVENTS
            or len(data["operations"]) > MAX_EVENTS or len(data["proposal_links"]) > MAX_EVENTS):
        raise WorkflowPolicyError(
            "Knowledge capture capacity exceeded; preserve source and review."
        )
    check_snapshot_size(result)
    return result


def _event(ctx, source, card, stamp, coverage_id):
    offset = length = None
    reason, evidence = "SOURCE_UNRESOLVED", "UNRESOLVED_SOURCE"
    if source.resolved:
        index = source.text.find(card.text)
        if index < 0:
            reason, evidence = "INTERPRETATION_UNVERIFIED", "UNSUPPORTED_INTERPRETATION"
        elif source.text.find(card.text, index + 1) >= 0:
            reason, evidence = "AMBIGUOUS_OCCURRENCE", "SOURCE_PRESENT"
        else:
            offset, length = source.offset + index, len(card.text)
            reason, evidence = "EMBEDDED_OR_RESERVED", "EXACT_SPAN"
    freshness = ("CURRENT_SOURCE" if source.resolved and source.current else
                 "SUPERSEDED_SOURCE" if source.resolved else "UNKNOWN")
    recorded = (source.kind == "ANALYST_TURN" and evidence == "EXACT_SPAN"
                and source.text == card.text
                and freshness == "CURRENT_SOURCE" and card.area == "PROCESS"
                and card.category in ("FACT", "QUESTION", "PROBLEM", "NEED")
                and card.status in ("DECLARED", "OPEN", "HYPOTHESIS"))
    if recorded:
        reason = "EXACT_CONTEXT_ONLY"
    elif freshness == "SUPERSEDED_SOURCE":
        reason = "SOURCE_STALE"
    event = {
        **stamp, "project_id": ctx.project_id, "analysis_id": ctx.analysis_id,
        "revision": 1, "prior_revision": 0, "event_kind": "CAPTURE", "actor": "POLICY",
        "policy_version": VERSION, "proposal_id": card.proposal_id, "topic": card.topic,
        "proposed_text": card.text, "area": card.area, "category": card.category,
        "proposed_status": card.status, "source": _source_ref(source, offset, length),
        "coverage_ref": coverage_id, "evidence_state": evidence, "freshness": freshness,
        "disposition": "RECORDED" if recorded else "QUARANTINED",
        "allowed_uses": ["AUDIT_ONLY", "INVESTIGATIVE_CONTEXT"] if recorded else ["AUDIT_ONLY"],
        "reason_codes": [reason],
    }
    return {"observation_id": _identity(event), **event}


@dataclass(frozen=True)
class Unit:
    source: Source
    cards: tuple[Candidate, ...] = ()
    warnings: tuple[str, ...] = ()
    expected_units: int = 1
    processed_units: int = 1
    failed: bool = False


def capture_batch(snapshot, ctx: Context, source, cards, stamp, *, warnings=(),
                  expected_units=1, processed_units=1, failed=False):
    """Single source convenience wrapper; source context is caller-resolved."""
    if not isinstance(cards, (tuple, list)) or not isinstance(warnings, (tuple, list)):
        raise _fail()
    return capture_units(snapshot, ctx, (Unit(source, tuple(cards), tuple(warnings),
                                               expected_units, processed_units, failed),), stamp)


def capture_units(snapshot, ctx: Context, units, stamp, *, document_latest=None):
    """Capture a bounded source part in one workflow revision and fingerprint.

    Each passage has its own coverage and exact source locator. document_latest
    comes only from the caller's locked repository lookup, never model output.
    """
    _scope(ctx, stamp)
    if not isinstance(units, (tuple, list)) or not 1 <= len(units) <= 12:
        raise _fail()
    normalized = []
    for unit in units:
        if not isinstance(unit, Unit):
            raise _fail()
        _validate_source(ctx, unit.source)
        if (not isinstance(unit.cards, tuple) or not isinstance(unit.warnings, tuple)
                or len(unit.warnings) > 32 or any(not isinstance(w, str) for w in unit.warnings)
                or not _integer(unit.expected_units) or not _integer(unit.processed_units)
                or unit.processed_units > unit.expected_units or type(unit.failed) is not bool
                or (unit.failed and unit.cards)):
            raise _fail()
        for card in unit.cards:
            _validate_candidate(card)
        normalized.append(Unit(
            unit.source, unit.cards,
            tuple(w if w in WARNINGS else "OTHER_WARNING" for w in unit.warnings),
            unit.expected_units, 0 if unit.failed else unit.processed_units, unit.failed,
        ))
    ids = [card.proposal_id for unit in normalized for card in unit.cards]
    if len(ids) > 4 or len(ids) != len(set(ids)):
        raise _fail()
    if document_latest is not None and (
        not _string(document_latest, 256)
        or any(unit.source.kind != "DOCUMENT_VERSION" for unit in normalized)
        or len({unit.source.source_id for unit in normalized}) != 1
        or any(unit.source.current != (unit.source.version == document_latest)
               for unit in normalized if unit.source.resolved)
    ):
        raise _fail()
    fingerprint = _digest({"kind": "CAPTURE", "units": [asdict(unit) for unit in normalized],
                           "document_latest": document_latest})
    data, latest, replay = _prepare(snapshot, ctx, stamp, fingerprint)
    if replay:
        return snapshot
    if document_latest is not None:
        doc_id = normalized[0].source.source_id
        for ident, old in list(latest.items()):
            ref = old["source"]
            if (ref["kind"] == "DOCUMENT_VERSION" and ref["source_id"] == doc_id
                    and ref["version"] != document_latest
                    and old["freshness"] != "SUPERSEDED_SOURCE"):
                retired = _invalidated(old, stamp)
                data["events"].append(retired)
                latest[ident] = retired
    fresh_ids = set()
    for index, unit in enumerate(normalized):
        source = unit.source
        ref = _source_ref(source)
        for coverage in data["coverage"]:
            old = coverage["source"]
            key = ("kind", "source_id", "version", "fragment", "context_offset")
            if (all(old[k] == ref[k] for k in key) and old["context_digest"] is not None
                    and ref["context_digest"] is not None
                    and (old["context_digest"], old["checksum"]) != (
                        ref["context_digest"], ref["checksum"])):
                raise WorkflowConflict("Immutable capture source changed.")
        coverage_id = _coverage_id(ctx.project_id, ctx.analysis_id, stamp["operation_id"], index)
        exact = 0
        for card in unit.cards:
            event = _event(ctx, source, card, stamp, coverage_id)
            ident = event["observation_id"]
            if data["proposal_links"].get(card.proposal_id, ident) != ident:
                raise WorkflowConflict("Capture proposal identity changed.")
            data["proposal_links"][card.proposal_id] = ident
            if (ident in latest and latest[ident]["freshness"] == "CURRENT_SOURCE"
                    and event["freshness"] != "CURRENT_SOURCE"):
                raise WorkflowConflict("Invalidate the prior observation before stale capture.")
            if ident not in latest:
                data["events"].append(event)
                latest[ident] = event
                fresh_ids.add(ident)
            exact += event["evidence_state"] == "EXACT_SPAN"
        data["coverage"].append({
            "coverage_id": coverage_id, "unit_index": index, "source": ref,
            "document_latest": document_latest,
            "operation_id": stamp["operation_id"], "state_version": stamp["state_version"],
            "expected_units": unit.expected_units, "processed_units": unit.processed_units,
            "candidate_count": len(unit.cards), "exact_matches": exact,
            "warnings": list(unit.warnings), "semantic_complete": False,
            "status": ("FAILED" if unit.failed else "PARTIAL" if (
                unit.warnings or unit.processed_units != unit.expected_units
                or not source.resolved) else "REVIEWED"),
        })
    # Advisory links are generated only for newly captured occurrences; no
    # transitive inference, no status change, no extra model invocation.
    for ident in sorted(fresh_ids):
        for other in sorted(latest):
            if ident == other or (other in fresh_ids and other < ident):
                continue
            relation = relation_record(latest[ident], latest[other], stamp)
            if relation:
                data["relations"].append(relation)
                if len(data["relations"]) > MAX_RELATIONS:
                    raise WorkflowPolicyError("Knowledge relation capacity exceeded.")
    return _finish(snapshot, data, ctx, stamp, fingerprint, "CAPTURE")


def _invalidated(old, stamp):
    return {
        **old, **stamp, "revision": old["revision"] + 1, "prior_revision": old["revision"],
        "event_kind": "INVALIDATE", "freshness": "SUPERSEDED_SOURCE",
        "disposition": "QUARANTINED", "allowed_uses": ["AUDIT_ONLY"],
        "reason_codes": ["SOURCE_STALE"],
    }


def retire_observation(snapshot, ctx: Context, identity, revision, stamp):
    """Trusted source invalidation, not a human reject or knowledge resolution."""
    _scope(ctx, stamp)
    if not _string(identity, 128) or not _integer(revision, 1):
        raise _fail()
    fingerprint = _digest({"kind": "INVALIDATE", "id": identity, "revision": revision})
    data, latest, replay = _prepare(snapshot, ctx, stamp, fingerprint)
    if replay:
        return snapshot
    old = latest.get(identity)
    if old is None or old["revision"] != revision:
        raise WorkflowConflict("Capture observation revision changed.")
    data["events"].append(_invalidated(old, stamp))
    return _finish(snapshot, data, ctx, stamp, fingerprint, "INVALIDATE")
