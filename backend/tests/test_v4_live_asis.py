"""Regression cases for evidence-first AS-IS projection, without a provider."""
import json

import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import Fragment, build_pack
from app.agent.evidence_live_asis import WIRE_V5
from app.agent.evidence_synthesis import validate_stage_output


@pytest.fixture
def return_case():
    observations = [
        ("start", "ACTIVITY", "Koordynator zakłada sprawę zwrotu."),
        ("send", "ACTIVITY", "Koordynator wysyła instrukcję."),
        ("close", "COMPLETION", "Po zgodnym zwrocie koordynator zamyka sprawę."),
        ("firstLink", "TRANSITION", "Po założeniu sprawy wysyła instrukcję."),
        ("closingLink", "TRANSITION", "Po instrukcji zgodny zwrot prowadzi do zamknięcia."),
        ("procedure", "CURRENT_RULE", "Procedura przewiduje 15 dni kalendarzowych."),
        ("template", "CURRENT_RULE", "Aktualny szablon przewiduje 10 dni roboczych."),
        ("pilot", "HISTORICAL_RULE", "Wycofany pilotaż przewidywał 7 dni."),
    ]
    snippets = [
        Fragment("project", "analysis", "ANALYST_TURN", key, "1", 1, "message", text)
        for key, _, text in observations
    ]
    pack = build_pack("project", "analysis", 1, "AS_IS_DRAFT", "", snippets, [])
    stage = {"pack": pack, "live": {"config_version": WIRE_V5}}
    wire = {
        "task": "AS_IS_DRAFT",
        "observations": [{"key": key, "kind": kind, "statement": text, "quote": text}
                         for key, kind, text in observations],
        "flow": [
            {"activity": "start", "role": None,
             "transitions": [{"target": "send", "evidence": "firstLink"}]},
            {"activity": "send", "role": None,
             "transitions": [{"target": "close", "evidence": "closingLink"}]},
            {"activity": "close", "role": None, "transitions": []},
        ],
        "conflicts": [{"question": "Która bieżąca reguła obowiązuje?",
                       "rules": ["procedure", "template"]}],
        "open_questions": [],
    }
    return stage, wire


def test_single_step_with_nonexistent_link_surfaces_gaps(return_case):
    stage, wire = return_case
    wire["flow"] = wire["flow"][:1]
    wire["flow"][0]["transitions"][0]["target"] = "pSendInstruction"
    draft = validate_stage_output(stage, json.dumps(wire))
    step, = draft["items"]
    assert step["next_keys"] == [] and step["order"] is None
    questions = [issue["question"] for issue in draft["exceptions"]]
    assert "Brak kroków docelowych w szkicu: pSendInstruction" in questions
    assert "Czynności spoza szkicu: send, close" in questions
    assert "Brak ścieżki poprawnego zakończenia procesu." in questions
    assert step["field_status"]["order"] == "UNKNOWN"
    assert step["field_status"]["next_keys"] == "UNCERTAIN"
    assert not draft["semantic_verified"]


def test_current_conflict_and_normal_completion_stay_separate(return_case):
    stage, wire = return_case
    draft = validate_stage_output(stage, json.dumps(wire))
    assert [(step["key"], step["next_keys"]) for step in draft["items"]] == [
        ("start", ["send"]), ("send", ["close"]), ("close", []),
    ]
    assert draft["items"][-1]["field_status"]["next_keys"] == "SOURCE_LINKED"
    assert all(step["order"] is None for step in draft["items"])
    conflict, = [issue for issue in draft["exceptions"] if issue["kind"] == "CONFLICT"]
    excerpts = {e["excerpt_id"]: e["text"] for e in stage["pack"]["excerpts"]}
    assert [excerpts[id_] for id_ in conflict["excerpt_ids"]] == [
        "Procedura przewiduje 15 dni kalendarzowych.",
        "Aktualny szablon przewiduje 10 dni roboczych.",
    ]
    assert not any(e["kind"] == "COVERAGE" for e in draft["exceptions"])


@pytest.mark.parametrize("use", ["conflict", "activity", "transition"])
def test_historical_rule_is_not_current_evidence(return_case, use):
    stage, wire = return_case
    if use == "conflict":
        wire["conflicts"][0]["rules"].append("pilot")
    elif use == "activity":
        wire["flow"][2]["activity"] = "pilot"
    else:
        wire["flow"][1]["transitions"][0]["evidence"] = "pilot"
    with pytest.raises(WorkflowPolicyError):
        validate_stage_output(stage, json.dumps(wire))
