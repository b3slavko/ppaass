"""LIVE AS-IS v6. Assign activity keys locally and resolve inline evidence."""
import json
from typing import Literal

from pydantic import Field

from app.agent.evidence_first import encode, fail, string
from app.agent.evidence_live_output import QuoteText, locate_quote
from app.agent.evidence_synthesis import Strict, _unique_pairs

WIRE_V6 = "v4-experiment-wire-v6"


class Role(Strict):
    name: str = Field(min_length=1, max_length=500)
    quote: QuoteText


class Link(Strict):
    target: Literal[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    quote: QuoteText


class Step(Strict):
    label: str = Field(min_length=1, max_length=500)
    quote: QuoteText
    role: Role | None
    completion: bool
    transitions: list[Link] = Field(max_length=4)


class Decision(Strict):
    question: str = Field(min_length=1, max_length=500)
    quotes: list[QuoteText] = Field(min_length=1, max_length=4)


class Conflict(Decision):
    quotes: list[QuoteText] = Field(min_length=2, max_length=4)


class InlineAsIsOutput(Strict):
    task: Literal["AS_IS_DRAFT"]
    historical_quotes: list[QuoteText] = Field(max_length=8)
    current_conflicts: list[Conflict] = Field(max_length=4)
    decisions: list[Decision] = Field(max_length=3)
    flow: list[Step] = Field(min_length=1, max_length=12)
    open_questions: list[str] = Field(max_length=4)


def project_inline(pack, wire):
    string(wire, 64_000)
    try:
        raw = InlineAsIsOutput.model_validate(json.loads(wire, object_pairs_hook=_unique_pairs))
    except (ValueError, RecursionError) as exc:
        raise fail() from exc

    excerpts = {e["excerpt_id"]: e["text"] for e in pack["excerpts"]}
    retired = [locate_quote(q, excerpts) for q in raw.historical_quotes]

    def current(quote):
        source, start, size = locate_quote(quote, excerpts)
        if any(source == old and start < pos + length and pos < start + size
               for old, pos, length in retired):
            raise fail()
        return source, start, size

    def cite(field, quote):
        source, offset, length = current(quote)
        return {"field": field, "excerpt_id": source, "offset": offset, "length": length}

    exceptions = []

    def issue(kind, question, quotes=()):
        if len(set(quotes)) != len(quotes):
            raise fail()
        sources = list(dict.fromkeys(current(q)[0] for q in quotes))
        exceptions.append({"kind": kind, "field": "task", "question": question,
                           "excerpt_ids": sources})

    for conflict in raw.current_conflicts:
        issue("CONFLICT", conflict.question, conflict.quotes)
    for decision in raw.decisions:
        issue("DECISION_REQUIRED", decision.question, decision.quotes)
    for question in raw.open_questions:
        issue("MISSING", question)
    if not any(step.completion for step in raw.flow):
        issue("MISSING", "Brak ścieżki poprawnego zakończenia procesu.")

    items = []
    for index, step in enumerate(raw.flow, 1):
        citations = [cite("label", step.quote)]
        unknown = [{"field": "order", "reason": "Kolejność do potwierdzenia przez analityka."}]
        if step.role:
            citations.append(cite("role", step.role.quote))
        else:
            unknown.append({"field": "role", "reason": "Brak udokumentowanej roli."})
        if step.completion:
            if step.transitions:
                raise fail()
            citations.append(cite("next_keys", step.quote))
        elif not step.transitions:
            unknown.append({"field": "next_keys", "reason": "Nieznany kolejny krok."})
        for quote in dict.fromkeys(link.quote for link in step.transitions):
            citations.append(cite("next_keys", quote))
        items.append({"key": f"S{index}", "label": step.label,
                      "role": step.role.name if step.role else None, "order": None,
                      "next_keys": [f"S{link.target}" for link in step.transitions],
                      "citations": citations, "uncertainties": unknown})
    return encode({"task": raw.task, "items": items, "exceptions": exceptions})
