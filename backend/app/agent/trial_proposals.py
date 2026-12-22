"""Non-authoritative suggestions scoped to a single analyst trial."""
import re
from typing import Annotated, Literal, get_args
from uuid import uuid4

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.trial_memory import area_of, decision_context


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


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    area: Area
    status: BusinessStatus
    topic: Topic
    text: str = Field(min_length=1, max_length=500)
    quote: str = Field(min_length=1, max_length=500)
    conflict: bool
    impact: str = Field(min_length=1, max_length=500)


# Restrict the wire schema to the provider's common subset. Local limits and
# evidence checks apply independently so a bad card cannot invalidate the draft.
def closed_object(properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


TRIAL_SCHEMA = closed_object({
    "reply": {"type": "string"},
    "proposals": {"type": "array", "items": closed_object({
        "area": {"type": "string", "enum": list(get_args(Area))},
        "status": {"type": "string", "enum": list(get_args(BusinessStatus))},
        "topic": {"type": "string"}, "text": {"type": "string"},
        "quote": {"type": "string"}, "conflict": {"type": "boolean"},
        "impact": {"type": "string"},
    })},
})


def validate_cards(raw, message: str) -> tuple[tuple[Proposal, ...], tuple[str, ...]]:
    if not isinstance(raw, list):
        return (), ("INVALID_PROPOSAL_SCHEMA",)
    cards, warnings = [], []
    topics = set()
    if len(raw) > 4:
        warnings.append("INVALID_PROPOSAL_SCHEMA")
    for entry in raw[:4]:
        if isinstance(entry, dict) and entry.get("quote") == "":
            if not 0 < len(message.strip()) <= 500:
                warnings.append("INVALID_SOURCE_QUOTE")
                continue
            entry = dict(entry, quote=message.strip())
        try:
            item = Proposal.model_validate(entry)
        except ValueError:
            warnings.append("INVALID_PROPOSAL_SCHEMA")
            continue
        if any("\x00" in field for field in (item.text, item.impact, item.quote)):
            warnings.append("INVALID_PROPOSAL_SCHEMA")
            continue
        key = (item.area, item.topic.casefold())
        if key[1] == "analyst_memory":
            warnings.append("INVALID_PROPOSAL_SCHEMA")
            continue
        if item.quote not in message:
            pattern = r"\s+".join(map(re.escape, item.quote.split()))
            match = re.search(pattern, message)
            if not match or len(match[0]) > 500:
                warnings.append("INVALID_SOURCE_QUOTE")
                continue
            item.quote = match[0]
        if key in topics:
            warnings.append("DUPLICATE_TOPIC")
        else:
            topics.add(key)
            cards.append(item)
    return tuple(cards), tuple(warnings)


def latest(events, topic, area):
    return next((e for e in reversed(events) if area_of(e) == area
                 and e["topic"].casefold() == topic.casefold()), None)


def prepare(events, proposals):
    cards = []
    for item in proposals:
        prior = latest(events, item.topic, item.area)
        active = prior and prior["status"] != "WITHDRAWN"
        if active and prior["text"] == item.text and prior["status"] == item.status:
            continue
        cards.append({
            **item.model_dump(), "id": str(uuid4()),
            "topic": prior["topic"] if prior else item.topic,
            "conflict": item.conflict or bool(active),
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
    events.append({**data, **stamp, "area": area, "text": text, "topic": topic})
    if len(decision_context(events)) > 4000:
        raise WorkflowPolicyError("Trial memory exceeds 4000 characters.")


def resolve(turns, events, data, stamp):
    card = next((p for t in turns for p in t.get("proposals", [])
                 if p["id"] == data["proposal_id"]), None)
    if not card:
        raise WorkflowPolicyError("Unknown proposal.")
    if card["resolution"]:
        raise WorkflowConflict("Proposal already resolved.")
    if data["action"] == "APPROVE":
        prior = latest(events, card["topic"], area_of(card))
        if (prior["state_version"] if prior else 0) != card["base_version"]:
            raise WorkflowConflict("Proposal superseded by a newer decision.")
        text = card["text"] if data["text"] is None else data["text"]
        save_entry(events, {"topic": card["topic"], "text": text, "area": area_of(card),
                            "status": data.get("status") or card.get("status", "OPEN"),
                            "proposal_id": card["id"]}, stamp)
    elif data["text"] is not None or data.get("status") is not None:
        raise WorkflowPolicyError("Cannot edit a rejected proposal.")
    card["resolution"] = {**stamp, "action": data["action"]}
