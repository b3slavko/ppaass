"""Experimental AS-IS response that assembles a draft from quoted observations."""
import json
from typing import Annotated, Literal

from pydantic import Field, ValidationError

from app.agent.evidence_first import encode, fail, string
from app.agent.evidence_live_output import QuoteText, locate_quote
from app.agent.evidence_synthesis import Strict, _unique_pairs

WIRE_V5 = "v4-experiment-wire-v5"
ObservationKey = Annotated[str, Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,31}$")]
ActivityKind = {"ACTIVITY", "COMPLETION"}


class Observation(Strict):
    key: ObservationKey
    kind: Literal["ACTIVITY", "COMPLETION", "ROLE", "TRANSITION",
                  "CURRENT_RULE", "HISTORICAL_RULE"]
    statement: str = Field(min_length=1, max_length=500)
    quote: QuoteText


class Transition(Strict):
    target: ObservationKey
    evidence: ObservationKey


class ActivitySelection(Strict):
    activity: ObservationKey
    role: ObservationKey | None
    transitions: list[Transition] = Field(max_length=4)


class CurrentConflict(Strict):
    question: str = Field(min_length=1, max_length=500)
    rules: list[ObservationKey] = Field(min_length=2, max_length=4)


class ObservationAsIsOutput(Strict):
    task: Literal["AS_IS_DRAFT"]
    observations: list[Observation] = Field(max_length=32)
    flow: list[ActivitySelection] = Field(max_length=12)
    conflicts: list[CurrentConflict] = Field(max_length=4)
    open_questions: list[str] = Field(max_length=4)


def project_observations(pack, wire):
    """Project the draft without treating inferred chronology as source evidence."""
    string(wire, 64_000)
    try:
        raw = ObservationAsIsOutput.model_validate(
            json.loads(wire, object_pairs_hook=_unique_pairs),
        )
    except (ValueError, ValidationError, RecursionError) as exc:
        raise fail() from exc

    excerpts = {excerpt["excerpt_id"]: excerpt["text"] for excerpt in pack["excerpts"]}
    observations = {item.key: item for item in raw.observations}
    selected = {step.activity for step in raw.flow}
    if len(observations) != len(raw.observations) or len(selected) != len(raw.flow):
        raise fail()
    locators = {key: locate_quote(item.quote, excerpts) for key, item in observations.items()}

    def observation(key, kinds):
        item = observations.get(key)
        if item is None or item.kind not in kinds:
            raise fail()
        return item

    def citation(key, field):
        excerpt_id, offset, length = locators[key]
        return {"field": field, "excerpt_id": excerpt_id, "offset": offset, "length": length}

    def exception(kind, question, keys=()):
        return {"kind": kind, "field": "task", "question": string(question, 500),
                "excerpt_ids": list(dict.fromkeys(locators[key][0] for key in keys))}

    items = []
    for step in raw.flow:
        activity = observation(step.activity, ActivityKind)
        citations = [citation(activity.key, "label")]
        uncertainties = [{"field": "order", "reason":
                          "Kolejność do potwierdzenia przez analityka."}]
        role = None
        if step.role is not None:
            role = observation(step.role, {"ROLE"}).statement
            citations.append(citation(step.role, "role"))
        else:
            uncertainties.append({"field": "role", "reason": "Brak udokumentowanej roli."})

        next_keys, missing = [], []
        transition_sources = set()
        for link in step.transitions:
            observation(link.evidence, {"TRANSITION"})
            if link.target not in selected:
                missing.append(link.target)
                continue
            next_keys.append(link.target)
            if link.evidence not in transition_sources:
                citations.append(citation(link.evidence, "next_keys"))
                transition_sources.add(link.evidence)
        if missing:
            uncertainties.append({"field": "next_keys", "reason":
                                  "Brak kroków docelowych w szkicu: " + ", ".join(missing)})
        elif not next_keys:
            if activity.kind == "COMPLETION":
                citations.append(citation(activity.key, "next_keys"))
            else:
                uncertainties.append({"field": "next_keys", "reason":
                                      "Brak udokumentowanego następnego kroku."})
        items.append({"key": activity.key, "label": activity.statement, "role": role,
                      "order": None, "next_keys": next_keys, "citations": citations,
                      "uncertainties": uncertainties})

    exceptions = [exception("MISSING", question) for question in raw.open_questions]
    for conflict in raw.conflicts:
        if len(set(conflict.rules)) != len(conflict.rules):
            raise fail()
        for key in conflict.rules:
            observation(key, {"CURRENT_RULE"})
        exceptions.append(exception("CONFLICT", conflict.question, conflict.rules))

    omitted = [item.key for item in raw.observations
               if item.kind in ActivityKind and item.key not in selected]
    # Keep one gap per batch so the canonical exception list remains bounded.
    if omitted:
        listed = ", ".join(omitted[:4]) + (" i inne" if len(omitted) > 4 else "")
        exceptions.append(exception("COVERAGE", "Czynności spoza szkicu: " + listed, omitted[:4]))
    if not any(observations[key].kind == "COMPLETION" for key in selected):
        exceptions.append(exception("MISSING", "Brak ścieżki poprawnego zakończenia procesu."))
    return encode({"task": raw.task, "items": items, "exceptions": exceptions})
