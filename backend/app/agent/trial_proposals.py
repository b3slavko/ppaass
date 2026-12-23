"""Non-authoritative suggestions scoped to a single analyst trial."""
from typing import Annotated, Literal, get_args
from uuid import uuid4

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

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


# Restrict the wire schema to the provider's common subset. Local limits and
# evidence checks apply independently so a bad card cannot invalidate the draft.
def closed_object(properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


EXTRACTION_SCHEMA = closed_object({
    "proposals": {"type": "array", "items": closed_object({
        "category": {"type": "string", "enum": list(get_args(Category))},
        "area": {"type": "string", "enum": list(get_args(Area))},
        "status": {"type": "string", "enum": list(get_args(BusinessStatus))},
        "topic": {"type": "string"}, "text": {"type": "string"},
        "target_id": {"type": "integer"}, "recommendation": {"type": "string"},
        "conflict": {"type": "boolean"},
        "impact": {"type": "string"},
        "activity_id": {"type": ["string", "null"]},
    })},
})


def validate_cards(raw, message: str, memory=None, activities=()):
    active_steps = {step["id"]: step for step in activities}
    targets = {value["entry_id"]: (area, topic)
               for area, entries in (memory or {}).items() if area != "LEGACY"
               for topic, value in entries.items()}
    if not isinstance(raw, list):
        return (), ("INVALID_PROPOSAL_SCHEMA",)
    cards, warnings = [], []
    topics = set()
    if len(raw) > 4:
        warnings.append("PROPOSAL_LIMIT_EXCEEDED")
    for entry in raw[:4]:
        if isinstance(entry, dict) and "activity" in entry:
            warnings.append("INVALID_PROPOSAL_SCHEMA")
            continue
        try:
            # Evidence comes only from the analyst turn. The model cannot supply it.
            item = Proposal(quote=message, **entry)
        except (TypeError, ValueError):
            warnings.append("INVALID_PROPOSAL_SCHEMA")
            continue
        fields = (item.text, item.impact, item.quote, item.recommendation, item.topic)
        if any("\x00" in field for field in fields):
            warnings.append("INVALID_PROPOSAL_SCHEMA")
            continue
        if item.target_id:
            target = targets.get(item.target_id)
            if not target or target[0] != item.area:
                warnings.append("INVALID_TARGET")
                continue
        if item.activity_id:
            if item.area != "PROCESS" or item.category != "PROBLEM" or (
                item.activity_id not in active_steps
            ):
                warnings.append("INVALID_ACTIVITY_TARGET")
            else:
                item.activity = active_steps[item.activity_id]
        topic = targets[item.target_id][1] if item.target_id else item.topic
        key = (item.area, topic.casefold())
        if key[1] == "analyst_memory":
            warnings.append("INVALID_PROPOSAL_SCHEMA")
            continue
        if key in topics:
            warnings.append("DUPLICATE_TOPIC")
        else:
            topics.add(key)
            cards.append(item)
    return tuple(cards), tuple(warnings)


def latest(events, topic, area):
    return register(events).get((area, topic.casefold()))


def prepare(events, proposals):
    cards = []
    by_id = {e["entry_id"]: e for e in register(events).values()}
    for item in proposals:
        prior = (by_id[item.target_id] if item.target_id
                 else latest(events, item.topic, item.area))
        active = prior and prior["status"] != "WITHDRAWN"
        if (active and prior["text"] == item.text and prior["status"] == item.status
                and prior.get("category") == item.category):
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
    prior = latest(events, data["topic"], area)
    topic = prior["topic"] if prior else data["topic"]
    event = {**data, **stamp, "area": area, "text": text, "topic": topic,
             "entry_id": prior["entry_id"] if prior else stamp["state_version"]}
    if prior and "category" not in event and prior.get("category"):
        event["category"] = prior["category"]
    if len(decision_context([*events, event])) > 4000:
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
                            "proposal_id": card["id"]}, stamp)
    elif any(data.get(k) is not None for k in (
        "text", "status", "area", "topic", "target_id", "target_version", "category"
    )):
        raise WorkflowPolicyError("Cannot edit a rejected proposal.")
    card["resolution"] = {**stamp, "action": data["action"]}
    if data["action"] == "APPROVE":
        card["resolution"].update({"selected_target_id": data.get("target_id", 0),
                                   "selected_version": data.get("target_version", 0)})


def restore(events, version, stamp):
    source = next((e for e in events if e["state_version"] == version), None)
    if not source or source["status"] == "WITHDRAWN" or area_of(source) == "LEGACY":
        raise WorkflowPolicyError("Choose a recorded active version.")
    entry = {k: source[k] for k in ("topic", "status", "text")}
    save_entry(events, {**entry, "area": area_of(source), "category": source.get("category"),
                        "restored_from": version}, stamp)
