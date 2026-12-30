"""Three dependent AS-IS stages inside one authorized provider response."""
import json
from typing import Annotated, Literal

from pydantic import Field

from app.agent.evidence_first import encode, fail, string
from app.agent.evidence_live_inline import WIRE_V7, indexed_context, project_inline
from app.agent.evidence_synthesis import Strict, _unique_pairs

Text = Annotated[str, Field(min_length=1, max_length=500)]
ACTIONS = {"ACTION", "END"}
CURRENT = ACTIONS | {"RULE", "METRIC"}


class Claim(Strict):
    source: str
    status: Literal["ACTION", "END", "RULE", "METRIC", "APPROVAL", "GAP",
                    "HISTORY", "PROPOSAL", "HYPOTHESIS", "DECLARATION"]
    statement: Text
    actor: Text | None


class Disagreement(Strict):
    left: str
    right: str
    question: Text


class Question(Strict):
    source: str
    question: Text


class Review(Strict):
    conflicts: list[Disagreement] = Field(max_length=4)
    decisions: list[Question] = Field(max_length=3)
    gaps: list[Question] = Field(max_length=4)


class Selection(Strict):
    source: str
    next_actions: list[str] = Field(max_length=4)


class StagedAsIs(Strict):
    task: Literal["AS_IS_DRAFT"]
    extraction: list[Claim] = Field(min_length=1, max_length=96)
    review: Review
    flow: list[Selection] = Field(min_length=1, max_length=12)


def _extract(raw, refs):
    claims = {}
    for claim in raw.extraction:
        key = claim.source
        if key in claims or key not in refs or not refs[key][2]:
            raise fail()
        string(claim.statement, 500)
        if claim.actor is not None:
            string(claim.actor, 500)
        claims[key] = claim
    return claims


def _require(claims, key, allowed):
    if key not in claims or claims[key].status not in allowed:
        raise fail()
    return claims[key]


def _review(review, claims):
    conflicts, decisions = [], []
    seen = set()
    for pair in review.conflicts:
        sides = frozenset((pair.left, pair.right))
        if len(sides) != 2 or sides in seen:
            raise fail()
        seen.add(sides)
        for key in sides:
            _require(claims, key, CURRENT)
        conflicts.append({"question": pair.question, "quotes": [pair.left, pair.right]})
    for item in review.decisions:
        _require(claims, item.source, {"APPROVAL"})
        decisions.append({"question": item.question, "quotes": [item.source]})
    for item in review.gaps:
        _require(claims, item.source, {"GAP", "HYPOTHESIS", "DECLARATION", "PROPOSAL"})
    return conflicts, decisions


def _flow(rows, claims):
    positions = {row.source: i for i, row in enumerate(rows, 1)}
    if len(positions) != len(rows):
        raise fail()
    steps = []
    for row in rows:
        claim = _require(claims, row.source, ACTIONS)
        role = {"name": claim.actor, "quote": row.source} if claim.actor else None
        links = []
        for target in row.next_actions:
            if target not in positions:
                raise fail()
            links.append({"target": positions[target], "quote": target})
        steps.append({"label": claim.statement, "quote": row.source, "role": role,
                      "completion": claim.status == "END", "transitions": links})
    return steps


def project_stages(pack, wire):
    string(wire, 64_000)
    try:
        raw = StagedAsIs.model_validate(json.loads(wire, object_pairs_hook=_unique_pairs))
    except (ValueError, RecursionError) as exc:
        raise fail() from exc
    _, refs = indexed_context(pack)
    claims = _extract(raw, refs)
    conflicts, decisions = _review(raw.review, claims)
    steps = _flow(raw.flow, claims)
    return project_reviewed(pack, claims, raw.review, raw.flow, steps, conflicts, decisions)


def project_reviewed(pack, claims, review, rows, steps, conflicts, decisions):
    _, refs = indexed_context(pack)
    gaps = [item.question for item in review.gaps]
    # Reuse the canonical projection. All referenced evidence has passed status checks.
    inline = encode({"task": "AS_IS_DRAFT", "historical_quotes": [], "flow": steps,
                     "current_conflicts": conflicts, "decisions": decisions,
                     "open_questions": gaps})
    draft = json.loads(project_inline(pack, inline, version=WIRE_V7))
    for index, gap in enumerate(review.gaps, len(conflicts) + len(decisions)):
        draft["exceptions"][index]["excerpt_ids"] = [refs[gap.source][0]]
    selected = {row.source for row in rows}
    missing = [k for k, c in claims.items() if c.status in ACTIONS and k not in selected]
    if missing:
        draft["exceptions"].append({
            "kind": "COVERAGE", "field": "task",
            "question": "Czynności pominięte w szkicu: " + ", ".join(missing),
            "excerpt_ids": list(dict.fromkeys(refs[k][0] for k in missing))[:4],
        })
    for item in draft["items"]:
        if item["next_keys"]:
            item["uncertainties"].append({"field": "next_keys",
                                          "reason": "Przejście wymaga sprawdzenia warunku."})
    return encode(draft)
