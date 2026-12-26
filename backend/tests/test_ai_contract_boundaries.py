"""Deterministic generated contract cases; no provider dispatch."""
import itertools
from dataclasses import replace
from unittest.mock import patch

import pytest
from app.agent.context import ContextSegment, TaskContext
from app.agent.trial_coach import REPLY_SCHEMA, trial_reply
from app.agent.trial_proposals import EXTRACTION_SCHEMA, validate_cards
from app.ai.gateway import AIError, AIResult, TaskModel
from app.quality.contract import FINDING_SCHEMA, QUALITY_SCHEMA
from app.quality.normalizer import FindingNormalizer, FindingValidationError

CARD_SCHEMA = EXTRACTION_SCHEMA["properties"]["proposals"]["items"]
CARD = {
    "category": "FACT", "area": "PROCESS", "status": "DECLARED",
    "topic": "Kanał", "text": "Zgłoszenia mailowe", "target_id": 0,
    "recommendation": "", "conflict": False, "impact": "Weryfikacja",
    "activity_id": None,
}
FINDING = {
    "category": "RISK", "severity": "HIGH", "description": "Ryzyko",
    "rationale": "Brak danych", "confidence": None, "evidence_refs": [],
    "next_action": None,
}


def test_generated_card_enum_and_boundary_combinations():
    props = CARD_SCHEMA["properties"]
    enums = [props[key]["enum"] for key in ("category", "area", "status")]
    checked = 0
    for category, area, status in itertools.product(*enums):
        for size in (1, 80):
            card = dict(CARD, category=category, area=area, status=status,
                        topic="ą" * size, text="ż" * 500, impact="ł",
                        recommendation="ń" * 500)
            details = []
            items, warnings = validate_cards([card], "synthetic", diagnostics=details)
            assert len(items) == 1 and not warnings and not details
            assert items[0].quote == "synthetic"
            checked += 1
    assert checked == 140


@pytest.mark.parametrize("field,value", [
    ("topic", ""), ("topic", " " * 3), ("topic", "a" * 81),
    ("topic", "Analyst_Memory"), ("topic", "a\nb"), ("topic", "a\x00b"),
    ("text", ""), ("text", " " * 3), ("text", "x" * 501),
    ("text", "\ud800"), ("impact", ""), ("impact", "x" * 501),
    ("impact", "x\x00"), ("recommendation", "x" * 501),
    ("target_id", -1), ("target_id", True), ("target_id", "1"),
    ("target_id", 99), ("conflict", "true"), ("status", "UNKNOWN"),
    ("category", "UNKNOWN"), ("area", "UNKNOWN"), ("activity_id", ""),
    ("activity_id", "x" * 37), ("activity_id", "missing"),
])
def test_generated_invalid_cards_have_safe_field_diagnostic(field, value):
    details = []
    items, warnings = validate_cards([dict(CARD, **{field: value})], "synthetic",
                                     diagnostics=details)
    assert not items and warnings and details
    assert all(item["index"] == 0 and item["field"] == field for item in details)
    assert all(set(item) == {"code", "index", "field", "reason"} for item in details)


def test_card_rejections_do_not_leak_arbitrary_fields_or_values():
    details = []
    cards, warnings = validate_cards([
        CARD, dict(CARD, topic="other", private_payload="secret-raw"),
        dict(CARD, topic="third", text="x" * 501),
    ], "synthetic", diagnostics=details)
    assert len(cards) == 1 and len(warnings) == 2
    assert "secret-raw" not in repr(details) and "private_payload" not in repr(details)
    assert details[0]["reason"] == "unexpected_field"
    assert details[1]["field"] == "text"


def test_invalid_activity_reference_rejected_not_silently_kept():
    steps = [{"id": "step-1", "label": "Krok"}]
    items, warnings = validate_cards([dict(CARD, activity_id="step-1")], "synthetic",
                                     activities=steps)
    assert not items and warnings == ("INVALID_ACTIVITY_TARGET",)
    items, warnings = validate_cards(
        [dict(CARD, category="PROBLEM", activity_id="step-1")], "synthetic",
        activities=steps,
    )
    assert not warnings and items[0].activity == steps[0]


def test_generated_quality_enum_and_boundary_combinations():
    props = FINDING_SCHEMA["properties"]
    checked = 0
    for category, severity, confidence in itertools.product(
        props["category"]["enum"], props["severity"]["enum"], (None, 0, 1),
    ):
        result, = FindingNormalizer().normalize({"findings": [
            dict(FINDING, category=category, severity=severity, confidence=confidence,
                 description="ą" * 2000, rationale="ż" * 3000),
        ]}, set(), strict=True)
        assert result.category == category and result.severity == severity
        assert result.confidence == confidence
        assert result.verification_status == "UNVERIFIED_CANDIDATE"
        checked += 1
    assert checked == 135


@pytest.mark.parametrize("field,value,code", [
    ("description", "\ud800", "QUALITY_INVALID_DESCRIPTION"),
    ("rationale", "x\x00", "QUALITY_INVALID_RATIONALE"),
    ("description", "x" * 2001, "QUALITY_INVALID_DESCRIPTION"),
    ("rationale", "x" * 3001, "QUALITY_INVALID_RATIONALE"),
    ("confidence", -0.01, "QUALITY_INVALID_CONFIDENCE"),
    ("confidence", float("nan"), "QUALITY_INVALID_CONFIDENCE"),
    ("next_action", "\ud800", "QUALITY_INVALID_NEXT_ACTION"),
])
def test_quality_invalid_bounds_and_unicode(field, value, code):
    with pytest.raises(FindingValidationError, match=code):
        FindingNormalizer().normalize({"findings": [
            dict(FINDING, **{field: value}),
        ]}, set(), strict=True)


def test_wire_schema_bounds_are_explicit_and_closed():
    props = CARD_SCHEMA["properties"]
    assert EXTRACTION_SCHEMA["properties"]["proposals"]["maxItems"] == 4
    for field, limit in (("topic", 80), ("text", 500), ("impact", 500),
                         ("recommendation", 500), ("activity_id", 36)):
        assert props[field]["maxLength"] == limit
    assert props["target_id"]["minimum"] == 0
    assert set(CARD_SCHEMA["required"]) == set(CARD)
    assert REPLY_SCHEMA["properties"]["reply"]["maxLength"] == 4000
    assert QUALITY_SCHEMA["properties"]["findings"]["maxItems"] == 30
    assert FINDING_SCHEMA["properties"]["confidence"]["maximum"] == 1
    assert set(FINDING_SCHEMA["required"]) == set(FINDING)


@pytest.mark.parametrize("reply,extra,reason", [
    ("x" * 4000, False, None),
    ("x" * 4001, False, "REPLY_TOO_LONG"),
    (" ", False, "INVALID_REPLY"),
    ("\ud800", False, "INVALID_REPLY"),
    ("OK", True, "INVALID_REPLY_FIELDS"),
])
def test_coach_boundary_and_unexpected_fields(reply, extra, reason):
    import json

    payload = {"reply": reply, "references": [], "extract_knowledge": False}
    if extra:
        payload["untrusted"] = "private"
    task = TaskModel("COACH", "openai", "gpt-4.1-mini", "https://invalid", "test")
    context = TaskContext("p", "a", "TRIAL", (ContextSegment("analyst", "1", "m"),), "c")
    result = AIResult(json.dumps(payload), "openai", task.model, "p", "s", "req", 1, {})
    with patch("app.agent.trial_coach.AIGateway.invoke", return_value=result) as invoke:
        if reason:
            with pytest.raises(AIError) as error:
                trial_reply(context, replace(task))
            assert error.value.diagnostic == reason
            assert error.value.invocation["request_id"] == "req"
            assert "private" not in str(error.value)
        else:
            assert trial_reply(context, task)[0] == reply
        invoke.assert_called_once()
