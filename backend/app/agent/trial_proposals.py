"""Non-authoritative suggestions scoped to a single analyst trial."""
from typing import Annotated, Literal, get_args
from uuid import uuid4

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
)

from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.trial_memory import area_of, decision_context, register


def normalize_topic(value: str) -> str:
    names = {
        "termin i harmonogram": "deadline", "zakres": "scope", "mierniki": "metrics",
        "spotkania": "meetings", "zespół": "team", "ryzyka": "risks", "styl pracy": "preference",
    }
    value = " ".join(value.split())
    key = value.casefold()
    return names.get(key, key if key in names.values() else value)


Topic = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80,
                           pattern=r"^[^\x00-\x1f\x7f]+$"),
    AfterValidator(normalize_topic),
]


Area = Literal["ANALYSIS", "PROCESS"]
BusinessStatus = Literal["OPEN", "HYPOTHESIS", "DECLARED", "CONFIRMED", "DECISION"]


Category = Literal["NEED", "FACT", "RULE", "PROBLEM", "CONSTRAINT", "DECISION", "QUESTION"]


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    category: Category
    area: Area
    status: BusinessStatus
    topic: Topic
    text: str = Field(min_length=1, max_length=500)
    quote: str = Field(min_length=1, max_length=4000)
    target_id: int = Field(ge=0)
    recommendation: str = Field(max_length=500)
    conflict: bool
    impact: str = Field(min_length=1, max_length=500)
    activity_id: str | None = Field(default=None, max_length=36)
    activity: dict | None = None


# Base GPT-4.1 structured-output profiles support these scalar/array bounds.
# Local validation remains mandatory for whitespace, Unicode and domain references.
def closed_object(properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


EXTRACTION_SCHEMA = closed_object({
    "proposals": {"type": "array", "maxItems": 4, "items": closed_object({
        "category": {"type": "string", "enum": list(get_args(Category))},
        "area": {"type": "string", "enum": list(get_args(Area))},
        "status": {"type": "string", "enum": list(get_args(BusinessStatus))},
        "topic": {"type": "string", "minLength": 1, "maxLength": 80},
        "text": {"type": "string", "minLength": 1, "maxLength": 500},
        "target_id": {"type": "integer", "minimum": 0},
        "recommendation": {"type": "string", "maxLength": 500},
        "conflict": {"type": "boolean"},
        "impact": {"type": "string", "minLength": 1, "maxLength": 500},
        "activity_id": {"type": ["string", "null"], "minLength": 1, "maxLength": 36},
    })},
})


# Never serialize Pydantic error input, ctx, message, or untrusted field names.
WIRE_FIELDS = frozenset(EXTRACTION_SCHEMA["properties"]["proposals"]["items"]["required"])
SAFE_FIELDS = WIRE_FIELDS | {"quote", "activity"}
SAFE_ERRORS = {
    "missing", "extra_forbidden", "string_type", "string_too_short", "string_too_long",
    "string_pattern_mismatch", "literal_error", "int_type", "bool_type",
    "greater_than_equal", "model_type", "string_unicode",
}


def safe_text(value):
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return "\x00" not in value


def validate_cards(raw, message: str, memory=None, activities=(), *, diagnostics=None):
    active_steps = {step["id"]: step for step in activities}
    targets = {value["entry_id"]: (area, topic)
               for area, entries in (memory or {}).items() if area != "LEGACY"
               for topic, value in entries.items()}
    cards, warnings = [], []
    details = [] if diagnostics is None else diagnostics

    def warn(code, index=None, field=None, reason=None):
        warnings.append(code)
        details.append({"code": code, "index": index, "field": field, "reason": reason})

    if not isinstance(raw, list):
        warn("INVALID_PROPOSAL_SCHEMA", reason="array_required")
        return (), tuple(warnings)
    topics = set()
    if len(raw) > 4:
        warn("PROPOSAL_LIMIT_EXCEEDED", reason="max_items")
    for index, entry in enumerate(raw[:4]):
        if not isinstance(entry, dict):
            warn("INVALID_PROPOSAL_SCHEMA", index, reason="object_required")
            continue
        if set(entry) - WIRE_FIELDS:
            warn("INVALID_PROPOSAL_SCHEMA", index, reason="unexpected_field")
            continue
        try:
            # Evidence comes only from the analyst turn. The model cannot supply it.
            item = Proposal(quote=message, **entry)
        except ValidationError as exc:
            warnings.append("INVALID_PROPOSAL_SCHEMA")
            for error in exc.errors(include_url=False, include_context=False,
                                    include_input=False):
                field = error["loc"][0] if error["loc"] else None
                reason = error["type"]
                details.append({
                    "code": "INVALID_PROPOSAL_SCHEMA", "index": index,
                    "field": field if field in SAFE_FIELDS else None,
                    "reason": reason if reason in SAFE_ERRORS else "validation_error",
                })
            continue
        fields = ("text", "impact", "quote", "recommendation", "topic", "activity_id")
        invalid = next((field for field in fields if getattr(item, field) is not None
                        and not safe_text(getattr(item, field))), None)
        if invalid:
            warn("INVALID_PROPOSAL_SCHEMA", index, invalid, "invalid_unicode")
            continue
        if item.activity_id == "":
            warn("INVALID_PROPOSAL_SCHEMA", index, "activity_id", "string_too_short")
            continue
        if item.target_id:
            target = targets.get(item.target_id)
            if not target or target[0] != item.area:
                warn("INVALID_TARGET", index, "target_id", "not_in_area")
                continue
        if item.activity_id:
            if item.area != "PROCESS" or item.category != "PROBLEM" or (
                item.activity_id not in active_steps
            ):
                warn("INVALID_ACTIVITY_TARGET", index, "activity_id", "not_applicable")
                continue
            item.activity = active_steps[item.activity_id]
        topic = targets[item.target_id][1] if item.target_id else item.topic
        key = (item.area, topic.casefold())
        if key[1] == "analyst_memory":
            warn("INVALID_PROPOSAL_SCHEMA", index, "topic", "reserved_topic")
            continue
        if key in topics:
            warn("DUPLICATE_TOPIC", index, "topic", "duplicate")
        else:
            topics.add(key)
            cards.append(item)
    return tuple(cards), tuple(warnings)


def latest(events, topic, area):
    return register(events).get((area, topic.casefold()))


def prepare(events, proposals, *, suppressed=None):
    cards = []
    by_id = {e["entry_id"]: e for e in register(events).values()}
    for item in proposals:
        prior = (by_id[item.target_id] if item.target_id
                 else latest(events, item.topic, item.area))
        active = prior and prior["status"] != "WITHDRAWN"
        if (active and prior["text"] == item.text and prior["status"] == item.status
                and prior.get("category") == item.category
                and not prior.get("knowledge_policy")):
            if suppressed is not None:
                suppressed.append({**item.model_dump(), "id": str(uuid4()),
                                   "capture_only": True, "existing_entry_id": prior["entry_id"],
                                   "existing_entry_version": prior["state_version"]})
            continue
        cards.append({
            **item.model_dump(), "id": str(uuid4()),
            "topic": prior["topic"] if prior else item.topic,
            "conflict": item.conflict or bool(active),
            "model_target_id": item.target_id, "model_topic": item.topic,
            "model_conflict": item.conflict,
            "match": "MODEL" if item.target_id else ("TOPIC" if active else "NONE"),
            "target_id": prior["entry_id"] if active else 0,
            "base_version": prior["state_version"] if prior else 0,
            "previous": {"text": prior["text"], "status": prior["status"]} if active else None,
            "resolution": None,
        })
    return cards


def save_entry(events, data, stamp):
    text = data["text"].strip()
    if (data["status"] == "WITHDRAWN") != (not text):
        raise WorkflowPolicyError("Provide text only for active trial entries.")
    area = area_of(data)
    if data["status"] != "WITHDRAWN" and (
        area == "LEGACY" or data["topic"].casefold() == "analyst_memory"
    ):
        raise WorkflowPolicyError("Choose a specific topic and register.")
    current = register(events)
    prior = current.get((area, data["topic"].casefold()))
    topic = prior["topic"] if prior else data["topic"]
    # Preserve old IDs and never reuse one, even after withdrawal.
    entry_id = prior["entry_id"] if prior else max(
        stamp["state_version"],
        max((e["entry_id"] for e in current.values()), default=0) + 1,
    )
    if prior and prior["state_version"] >= stamp["state_version"]:
        raise WorkflowConflict("Entry already changed in this revision.")
    event = {**data, **stamp, "area": area, "text": text, "topic": topic,
             "entry_id": entry_id}
    if prior and "category" not in event and prior.get("category"):
        event["category"] = prior["category"]
    from app.config import settings

    extended = (settings.knowledge_policy_version in ("v2", "v3")
                or any(e.get("knowledge_policy", {}).get("schema_version") == 2 for e in events)
                or len(decision_context(events)) > 4000)
    if extended:
        # Keep legacy over-limit records readable; reject growth beyond approved ceilings.
        candidate = register([*events, event])
        active = sum(e["status"] != "WITHDRAWN" for e in candidate.values())
        previous_active = sum(e["status"] != "WITHDRAWN" for e in current.values())
        if active > max(500, previous_active) or len(events) >= 5000:
            raise WorkflowPolicyError("Knowledge register capacity exceeded.")
        decision_context([*events, event])  # Validate every record; no context truncation.
    elif len(decision_context([*events, event])) > 4000:
        raise WorkflowPolicyError("Trial memory exceeds 4000 characters.")
    events.append(event)


def destination(events, card, data):
    area, topic = area_of(card), card["topic"]
    prior = latest(events, topic, area)
    if (prior["state_version"] if prior else 0) != card["base_version"]:
        raise WorkflowConflict("Proposal superseded by a newer decision.")
    target = data.get("target_id")
    if target is None:
        if any(data.get(k) is not None for k in ("topic", "area", "target_version")):
            raise WorkflowPolicyError("Choose a destination.")
        if prior and prior["status"] != "WITHDRAWN":
            raise WorkflowPolicyError("Explicit target and version required for replacement.")
        return area, topic
    if target == 0:
        if not data.get("area") or not data.get("topic") or data.get("target_version") != 0:
            raise WorkflowPolicyError("Specify a new topic and area.")
        existing = latest(events, data["topic"], data["area"])
        if existing and existing["status"] != "WITHDRAWN":
            raise WorkflowConflict("Select the existing entry to update it.")
        return data["area"], data["topic"]
    if data.get("area") or data.get("topic"):
        raise WorkflowPolicyError("An existing target determines the topic and area.")
    for event in register(events).values():
        if (event["entry_id"] == target and event["area"] != "LEGACY"
                and event["status"] != "WITHDRAWN"
                and event["state_version"] == data.get("target_version")):
            return event["area"], event["topic"]
    raise WorkflowConflict("Target missing or superseded.")


def resolve(turns, events, data, stamp):
    card = next((p for t in turns for p in t.get("proposals", [])
                 if p["id"] == data["proposal_id"]), None)
    if not card:
        raise WorkflowPolicyError("Unknown proposal.")
    if card["resolution"]:
        raise WorkflowConflict("Proposal already resolved.")
    if data["action"] == "APPROVE":
        area, topic = destination(events, card, data)
        text = card["text"] if data["text"] is None else data["text"]
        save_entry(events, {"topic": topic, "text": text, "area": area,
                            "status": data.get("status") or card.get("status", "OPEN"),
                            "category": data.get("category") or card.get("category"),
                            "proposal_id": card["id"],
                            **({"source": card["source"]} if card.get("source") else {})}, stamp)
    elif any(data.get(k) is not None for k in (
        "text", "status", "area", "topic", "target_id", "target_version", "category"
    )):
        raise WorkflowPolicyError("Cannot edit a rejected proposal.")
    card["resolution"] = {**stamp, "action": data["action"]}
    if data["action"] == "APPROVE":
        card["resolution"].update({"selected_target_id": data.get("target_id", 0),
                                   "selected_version": data.get("target_version", 0)})


def restore(events, version, stamp, *, entry_id=None):
    # A legacy version-only request remains valid only if it identifies one event.
    prefix = []
    matches = []
    for event in events:
        prefix.append(event)
        if event["state_version"] != version:
            continue
        identity = register(prefix)[(area_of(event), event["topic"].casefold())]["entry_id"]
        if entry_id is None or identity == entry_id:
            matches.append(event)
    if len(matches) > 1:
        raise WorkflowConflict("Select the entry ID as well as the historical version.")
    source = matches[0] if matches else None
    if not source or source["status"] == "WITHDRAWN" or area_of(source) == "LEGACY":
        raise WorkflowPolicyError("Choose a recorded active version.")
    entry = {k: source[k] for k in ("topic", "status", "text")}
    save_entry(events, {**entry, "area": area_of(source), "category": source.get("category"),
                        "restored_from": version,
                        **{key: source[key] for key in (
                            "source", "proposal_id", "knowledge_policy",
                            "evidence_associations", "human_confirmation",
                        ) if key in source}}, stamp)
