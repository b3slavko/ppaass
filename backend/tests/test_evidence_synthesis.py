"""AS-IS synthesis boundary: exact citations do not establish truth."""
import json
from copy import deepcopy
from pathlib import Path

import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import Fragment, build_pack
from app.agent.evidence_synthesis import validate_output

FIELDS = ("label", "role", "order", "next_keys")


def fixture():
    pack = build_pack("p", "a", 2, "AS_IS_DRAFT", "zwrot", [
        Fragment("p", "a", "ANALYST_TURN", "t", "1", 1, "message",
                 "📦 Pracownik przyjmuje zwrot sprzętu."),
    ], [])
    excerpt = pack["excerpts"][0]["excerpt_id"]
    raw = {"task": "AS_IS_DRAFT", "items": [{
        "key": "step1", "label": "Przyjęcie zwrotu", "role": "Pracownik",
        "order": None, "next_keys": [],
        "citations": [{"field": field, "excerpt_id": excerpt, "offset": 2, "length": 9}
                      for field in ("label", "role")],
        "uncertainties": [{"field": field, "reason": "Brak danych"} for field in
                          ("order", "next_keys")],
    }], "exceptions": []}
    return pack, raw


def test_source_linked_not_verified_and_unknowns():
    pack, raw = fixture()
    draft = validate_output(pack, json.dumps(raw))
    item, = draft["items"]
    assert item["field_status"] == {"label": "SOURCE_LINKED", "role": "SOURCE_LINKED",
                                    "order": "UNKNOWN", "next_keys": "UNCERTAIN"}
    assert item["citations"][0]["quote"] == "Pracownik"
    assert draft["disposition"] == "DRAFT"
    assert draft["semantic_verified"] is False
    assert {e["field"] for e in draft["exceptions"]} >= {"step1.order", "step1.next_keys"}


@pytest.mark.parametrize("case", [
    "authority", "foreign_citation", "out_of_range", "missing_target", "duplicate_key",
    "unmarked_field", "wrong_task", "invalid_unicode", "unknown_field", "duplicate_json_key",
])
def test_f03_rejects_invalid_output(case):
    pack, raw = fixture()
    oracle = json.loads(Path(
        "docs/evaluation/fixtures/evidence-f03-asis-output.json"
    ).read_text(encoding="utf-8"))
    assert any(c["change"] == case and c["expected"] == "REJECT" for c in oracle["cases"])
    item = raw["items"][0]
    if case == "authority":
        item["status"] = "CONFIRMED"
    elif case == "foreign_citation":
        item["citations"][0]["excerpt_id"] = "foreign"
    elif case == "out_of_range":
        item["citations"][0]["length"] = 10000
    elif case == "missing_target":
        item["next_keys"] = ["missing"]
    elif case == "duplicate_key":
        raw["items"].append(deepcopy(item))
    elif case == "unmarked_field":
        item["uncertainties"] = []
    elif case == "wrong_task":
        raw["task"] = "FINDINGS_DRAFT"
    elif case == "invalid_unicode":
        item["label"] = "\ud800"
    elif case == "unknown_field":
        item["citations"][0]["field"] = "status"
    wire = json.dumps(raw)
    if case == "duplicate_json_key":
        wire = wire.replace('"task":', '"task":"AS_IS_DRAFT","task":', 1)
    with pytest.raises(WorkflowPolicyError):
        validate_output(pack, wire)


def test_empty_draft_reports_missing_and_coverage():
    pack, _ = fixture()
    draft = validate_output(pack, '{"task":"AS_IS_DRAFT","items":[],"exceptions":[]}')
    assert draft["items"] == []
    assert any(e["kind"] == "MISSING" for e in draft["exceptions"])
    assert draft["coverage"]["semantic_complete"] is False
