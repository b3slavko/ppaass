"""V4 findings/recommendations: typed prerequisites and no automatic authority."""
import json
from copy import deepcopy

import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import Fragment, build_pack
from app.agent.evidence_synthesis import validate_output

TASKS = ("FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT")


def fixture(task):
    kind = "AS_IS" if task == "FINDINGS_DRAFT" else "BUSINESS_FINDING"
    pack = build_pack("p", "a", 8, task, "opóźnienia", [
        Fragment("p", "a", "ANALYST_TURN", "t", "1", 1, "message",
                 "Podejrzewamy, że ręczna weryfikacja opóźnia odbiór."),
    ], [{"kind": "SYNTHESIS_PREREQUISITE", "artifact_kind": kind,
         "artifact_id": "artifact-1", "revision": 2, "status": "CONFIRMED",
         "data": {"label": "Weryfikacja"} if kind == "AS_IS" else {"problem": "Opóźnienia"}}])
    excerpt = pack["excerpts"][0]["excerpt_id"]
    if task == "FINDINGS_DRAFT":
        fields = {"problem": "Opóźnienie odbioru", "cause_hypothesis": "Ręczna weryfikacja",
                  "impact": None}
        link = "activity_refs"
        uncertain = ("cause_hypothesis", "impact")
        cited = ("problem", "cause_hypothesis")
    else:
        fields = {"change": "Pomiar czasu weryfikacji", "expected_benefit": "Skrócenie czasu",
                  "tradeoff": None}
        link = "finding_refs"
        uncertain = ("expected_benefit", "tradeoff")
        cited = ("change",)
    raw = {"task": task, "items": [{
        "key": "item1", **fields, link: [{"id": "artifact-1", "revision": 2}],
        "citations": [{"field": field, "excerpt_id": excerpt, "offset": 0, "length": 11}
                      for field in cited],
        "uncertainties": [{"field": field, "reason": "Wymaga weryfikacji"}
                          for field in uncertain],
    }], "exceptions": [{"kind": "MISSING", "field": "task",
                        "question": "Jaki jest rzeczywisty czas?", "excerpt_ids": [excerpt]}]}
    return pack, raw, link


@pytest.mark.parametrize("task", TASKS)
def test_draft_links_and_uncertainty(task):
    pack, raw, link = fixture(task)
    draft = validate_output(pack, json.dumps(raw))
    item, = draft["items"]
    assert item[link] == [{"id": "artifact-1", "revision": 2}]
    assert draft["disposition"] == "DRAFT" and not draft["semantic_verified"]
    assert all(e["status"] == "OPEN" for e in draft["exceptions"])
    if task == "FINDINGS_DRAFT":
        assert item["field_status"]["cause_hypothesis"] == "HYPOTHESIS"
    else:
        assert item["field_status"]["expected_benefit"] == "PROJECTION"


@pytest.mark.parametrize("task", TASKS)
@pytest.mark.parametrize("attack", ["foreign", "stale", "duplicate", "empty",
                                    "authority", "uncertainty", "wrong_field", "bad_quote"])
def test_invalid_links_and_output(task, attack):
    pack, raw, link = fixture(task)
    item = raw["items"][0]
    if attack == "foreign":
        item[link][0]["id"] = "foreign"
    elif attack == "stale":
        item[link][0]["revision"] = 1
    elif attack == "duplicate":
        item[link].append(deepcopy(item[link][0]))
    elif attack == "empty":
        item[link] = []
    elif attack == "authority":
        item["status"] = "CONFIRMED"
    elif attack == "uncertainty":
        item["uncertainties"] = []
    elif attack == "wrong_field":
        item["citations"][0]["field"] = "status"
    elif attack == "bad_quote":
        item["citations"][0]["offset"] = 10000
    with pytest.raises(WorkflowPolicyError):
        validate_output(pack, json.dumps(raw))
