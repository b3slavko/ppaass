"""Experimental AS-IS response with source quotations instead of guessed offsets."""
import json
from typing import Literal

from pydantic import Field, ValidationError

from app.agent.evidence_first import encode, fail, string
from app.agent.evidence_synthesis import AsIsActivity, ExceptionItem, Strict, _unique_pairs

WIRE_V3 = "v4-experiment-wire-v3"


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


def citation(field, quote, excerpts):
    source = excerpts.get(quote.excerpt_id)
    text = string(quote.text, 800)
    if source is None or (offset := source.find(text)) < 0:
        raise fail()
    if source.find(text, offset + 1) >= 0:
        raise fail()
    return {"field": field, "excerpt_id": quote.excerpt_id,
            "offset": offset, "length": len(text)}


def resolve_quotes(pack, wire):
    """Project exact, unambiguous quotes into the existing checked citation format."""
    string(wire, 64_000)
    try:
        raw = QuotedAsIsOutput.model_validate(json.loads(wire, object_pairs_hook=_unique_pairs))
    except (ValueError, ValidationError, RecursionError) as exc:
        raise fail() from exc
    excerpts = {excerpt["excerpt_id"]: excerpt["text"] for excerpt in pack["excerpts"]}
    items = []
    for item in raw.items:
        citations, uncertainties = [], []
        for field, evidence in item.evidence:
            if isinstance(evidence, QuotedField):
                citations.extend(
                    citation(field, quote, excerpts)
                    for quote in [evidence.quote, *evidence.additional_quotes]
                )
            if evidence.uncertainty is not None:
                uncertainties.append({"field": field, "reason": evidence.uncertainty})
        items.append({**item.model_dump(exclude={"evidence"}), "citations": citations,
                      "uncertainties": uncertainties})
    return encode({"task": raw.task, "items": items,
                   "exceptions": [item.model_dump() for item in raw.exceptions]})
