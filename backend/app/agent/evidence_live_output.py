"""Experimental AS-IS response with source quotations instead of guessed offsets."""
import json
from typing import Annotated, Literal

from pydantic import Field, ValidationError

from app.agent.evidence_first import encode, fail, string
from app.agent.evidence_synthesis import (
    AsIsActivity,
    ExceptionItem,
    FieldName,
    Strict,
    _unique_pairs,
)

WIRE_V3 = "v4-experiment-wire-v3"
WIRE_V4 = "v4-experiment-wire-v4"


class Quotation(Strict):
    excerpt_id: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=800)


class QuotedField(Strict):
    quote: Quotation
    additional_quotes: list[Quotation] = Field(max_length=3)
    uncertainty: str | None = Field(min_length=1, max_length=500)


class UnknownField(Strict):
    uncertainty: str = Field(min_length=1, max_length=500)


class ActivityEvidence(Strict):
    label: QuotedField | UnknownField
    role: QuotedField | UnknownField
    order: QuotedField | UnknownField
    next_keys: QuotedField | UnknownField


class QuotedActivity(AsIsActivity):
    evidence: ActivityEvidence


class QuotedAsIsOutput(Strict):
    task: Literal["AS_IS_DRAFT"]
    items: list[QuotedActivity] = Field(max_length=12)
    exceptions: list[ExceptionItem] = Field(max_length=12)


QuoteText = Annotated[str, Field(min_length=1, max_length=800)]


class TextQuotedField(Strict):
    quote: QuoteText
    additional_quotes: list[QuoteText] = Field(max_length=3)
    uncertainty: str | None = Field(min_length=1, max_length=500)


class TextActivityEvidence(Strict):
    label: TextQuotedField | UnknownField
    role: TextQuotedField | UnknownField
    order: TextQuotedField | UnknownField
    next_keys: TextQuotedField | UnknownField


class TextQuotedActivity(AsIsActivity):
    evidence: TextActivityEvidence


class ExceptionTarget(Strict):
    item_key: str = Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,31}$")
    field: FieldName


class TextQuotedException(Strict):
    kind: Literal["MISSING", "CONFLICT", "UNSUPPORTED", "COVERAGE", "DECISION_REQUIRED"]
    target: ExceptionTarget | None
    question: str = Field(min_length=1, max_length=500)
    quotes: list[QuoteText] = Field(max_length=4)


class TextQuotedAsIsOutput(Strict):
    task: Literal["AS_IS_DRAFT"]
    items: list[TextQuotedActivity] = Field(max_length=12)
    exceptions: list[TextQuotedException] = Field(max_length=12)


def quote_offset(source, text):
    if source is None or (offset := source.find(text)) < 0:
        raise fail()
    if source.find(text, offset + 1) >= 0:
        raise fail()
    return offset


def locate_quote(quote, excerpts):
    if isinstance(quote, Quotation):
        text = string(quote.text, 800)
        return quote.excerpt_id, quote_offset(excerpts.get(quote.excerpt_id), text), len(text)
    text = string(quote, 800)
    matches = [(excerpt_id, source) for excerpt_id, source in excerpts.items() if text in source]
    if len(matches) != 1:
        raise fail()
    excerpt_id, source = matches[0]
    return excerpt_id, quote_offset(source, text), len(text)


def resolve_quotes(pack, wire, *, config_version=WIRE_V3):
    """Project exact, unambiguous quotes into the existing checked citation format."""
    string(wire, 64_000)
    model = TextQuotedAsIsOutput if config_version == WIRE_V4 else QuotedAsIsOutput
    try:
        raw = model.model_validate(json.loads(wire, object_pairs_hook=_unique_pairs))
    except (ValueError, ValidationError, RecursionError) as exc:
        raise fail() from exc
    excerpts = {excerpt["excerpt_id"]: excerpt["text"] for excerpt in pack["excerpts"]}
    items = []
    for item in raw.items:
        citations, uncertainties = [], []
        for field, evidence in item.evidence:
            if isinstance(evidence, (QuotedField, TextQuotedField)):
                for quote in [evidence.quote, *evidence.additional_quotes]:
                    excerpt_id, offset, length = locate_quote(quote, excerpts)
                    citations.append({"field": field, "excerpt_id": excerpt_id,
                                      "offset": offset, "length": length})
            if evidence.uncertainty is not None:
                uncertainties.append({"field": field, "reason": evidence.uncertainty})
        items.append({**item.model_dump(exclude={"evidence"}), "citations": citations,
                      "uncertainties": uncertainties})
    exceptions = []
    for item in raw.exceptions:
        if isinstance(item, TextQuotedException):
            ids = dict.fromkeys(locate_quote(quote, excerpts)[0] for quote in item.quotes)
            target = item.target
            field = "task" if target is None else f"{target.item_key}.{target.field}"
            exceptions.append({**item.model_dump(exclude={"quotes", "target"}), "field": field,
                               "excerpt_ids": list(ids)})
        else:
            exceptions.append(item.model_dump())
    return encode({"task": raw.task, "items": items, "exceptions": exceptions})
