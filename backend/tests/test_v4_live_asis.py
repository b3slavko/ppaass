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


@pytest.fixture
def inline_case(return_case):
    stage, previous = return_case
    stage["live"]["config_version"] = "v4-experiment-wire-v6"
    quotes = [o["quote"] for o in previous["observations"]]
    return stage, {
        "task": "AS_IS_DRAFT", "historical_quotes": [quotes[7]],
        "current_conflicts": [{"question": "15 czy 10?", "quotes": quotes[5:7]}],
        "decisions": [{"question": "Kto decyduje?", "quotes": [quotes[5]]}],
        "flow": [
            {"label": quotes[0], "quote": quotes[0], "role": None,
             "completion": False, "transitions": [{"target": 2, "quote": quotes[3]}]},
            {"label": quotes[1], "quote": quotes[1], "role": None,
             "completion": False, "transitions": [{"target": 3, "quote": quotes[4]}]},
            {"label": quotes[2], "quote": quotes[2], "role": {
                "name": "Koordynator", "quote": quotes[2]},
             "completion": True, "transitions": []},
        ], "open_questions": [],
    }


def test_inline_references_and_reserved_decision(inline_case):
    stage, wire = inline_case
    draft = validate_stage_output(stage, json.dumps(wire))
    assert [i["next_keys"] for i in draft["items"]] == [["S2"], ["S3"], []]
    assert draft["items"][2]["role"] == "Koordynator"
    assert draft["items"][2]["field_status"]["next_keys"] == "SOURCE_LINKED"
    assert draft["items"][0]["order"] is None
    conflict, decision = draft["exceptions"][:2]
    assert conflict["kind"] == "CONFLICT" and len(conflict["excerpt_ids"]) == 2
    assert decision["kind"] == "DECISION_REQUIRED" and decision["status"] == "OPEN"


@pytest.mark.parametrize("error", ["text", "outside", "pilot", "duplicate", "invented"])
def test_inline_invalid_evidence(inline_case, error):
    stage, wire = inline_case
    quotes = wire["current_conflicts"][0]["quotes"]
    if error in ("text", "outside"):
        wire["flow"][0]["transitions"][0]["target"] = "Wysyła instrukcję" if error == "text" else 4
    elif error == "pilot":
        quotes[0] = wire["historical_quotes"][0]
    elif error == "duplicate":
        quotes[0] = quotes[1]
    else:
        wire["historical_quotes"] = ["Nieistniejący cytat"]
    with pytest.raises(WorkflowPolicyError):
        validate_stage_output(stage, json.dumps(wire))


def test_closing_step_cannot_continue(inline_case):
    stage, wire = inline_case
    wire["flow"][-1]["transitions"] = wire["flow"][0]["transitions"]
    with pytest.raises(WorkflowPolicyError):
        validate_stage_output(stage, json.dumps(wire))


def test_inline_maximum_steps_and_missing_closure(inline_case):
    stage, wire = inline_case
    wire["flow"] = [{**wire["flow"][0], "transitions": []} for _ in range(12)]
    draft = validate_stage_output(stage, json.dumps(wire))
    assert draft["items"][-1]["key"] == "S12"
    assert any("zakończenia" in e["question"] for e in draft["exceptions"])
    wire["flow"].append(wire["flow"][0])
    with pytest.raises(WorkflowPolicyError):
        validate_stage_output(stage, json.dumps(wire))


def test_indexed_duplicate_unicode_text_has_exact_source_and_offset():
    from app.agent.evidence_live_inline import WIRE_V7, live_context

    texts = ["Zgłoszenie. Żądanie przyjęto.", "Żądanie przyjęto."]
    snippets = [Fragment("project", "analysis", "ANALYST_TURN", str(i), "1", 1, "message", t)
                for i, t in enumerate(texts)]
    pack = build_pack("project", "analysis", 1, "AS_IS_DRAFT", "", snippets, [])
    stage = {"pack": pack, "live": {"config_version": WIRE_V7}}
    context = live_context(pack, WIRE_V7)
    assert live_context(pack, WIRE_V5) == pack["context"]
    source = next(e for e in context["excerpts"] if len(e["spans"]) == 2)
    ref = next(k for k, v in source["spans"].items() if v == texts[1])
    wire = {"task": "AS_IS_DRAFT", "current_conflicts": [], "historical_quotes": [],
            "decisions": [], "open_questions": [], "flow": [
                {"label": "Przyjęcie", "quote": ref, "role": None,
                 "completion": False, "transitions": []}]}
    draft = validate_stage_output(stage, json.dumps(wire))
    citation, = draft["items"][0]["citations"]
    assert citation["excerpt_id"] == source["excerpt_id"]
    assert citation["offset"] == texts[0].index(texts[1])
    assert citation["quote"] == texts[1]
    for bad in ["R96", texts[1]]:
        wire["flow"][0]["quote"] = bad
        with pytest.raises(WorkflowPolicyError):
            validate_stage_output(stage, json.dumps(wire))
    wire["flow"][0]["quote"] = ref
    wire["historical_quotes"] = [ref]
    with pytest.raises(WorkflowPolicyError):
        validate_stage_output(stage, json.dumps(wire))


def test_indexed_context_preserves_text_and_rejects_overflow():
    from app.agent.evidence_live_inline import indexed_context

    text = "Krok. " * 10
    pack = {"context": {"excerpts": [{"excerpt_id": str(i), "text": text} for i in range(12)]}}
    context, refs = indexed_context(pack)
    assert len(refs) == 96 and refs["R96"][0] == "11"
    assert all("".join(e["spans"].values()) == text for e in context["excerpts"])
    pack["context"]["query"] = "x" * 11900
    with pytest.raises(WorkflowPolicyError):
        indexed_context(pack)
