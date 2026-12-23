import json

import pytest
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.trial_memory import decision_context
from app.agent.trial_proposals import prepare, resolve, save_entry, validate_cards


def test_separate_registers_and_legacy_entries():
    events = [{"topic": "deadline", "text": "6 tygodni", "status": "DECISION", "state_version": 1},
              {"topic": "analyst_memory", "text": "5 dni", "status": "OPEN", "state_version": 2}]
    raw = {"category": "RULE",
           "area": "PROCESS", "topic": "deadline", "status": "DECLARED", "target_id": 0,
           "recommendation": "",
           "text": "2 dni", "impact": "KPI", "conflict": False}
    items, warnings = validate_cards([raw, dict(raw, area="ANALYSIS")], "2 dni")
    assert not warnings
    card, other = prepare(events, items)
    assert card["previous"] is None and card["quote"] == "2 dni"
    assert other["conflict"]
    turns = [{"proposals": [card, other]}]
    action = {"action": "APPROVE", "text": None, "proposal_id": card["id"], "status": "OPEN"}
    resolve(turns, events, action, {"state_version": 3})
    memory = json.loads(decision_context(events))
    assert memory["PROCESS"]["deadline"]["status"] == "OPEN"
    assert memory["ANALYSIS"]["deadline"]["text"] == "6 tygodni"
    assert memory["LEGACY"]["analyst_memory"]["text"] == "5 dni"
    save_entry(events, dict(events[0], area="ANALYSIS", text="4 tygodnie"), {"state_version": 4})
    with pytest.raises(WorkflowConflict):
        resolve(turns, events, dict(action, proposal_id=other["id"]), {"state_version": 5})
    with pytest.raises(WorkflowPolicyError):
        resolve(turns, events, dict(action, proposal_id=other["id"], action="REJECT"),
                {"state_version": 5})
    save_entry(events, {"topic": "deadline", "area": "PROCESS", "status": "WITHDRAWN",
                        "text": ""}, {"state_version": 5})
    assert "PROCESS" not in json.loads(decision_context(events))


def test_quote_boundaries_and_reserved_topic():
    raw = {"category": "RULE",
           "area": "PROCESS", "topic": "Termin", "status": "OPEN", "target_id": 0,
           "recommendation": "",
           "text": "2 dni", "impact": "KPI", "conflict": False}
    assert validate_cards([raw], "x"*4000)[0][0].quote == "x"*4000
    assert not validate_cards([raw], "x"*4001)[0]
    assert not validate_cards([dict(raw, topic="Analyst_Memory")], "2 dni")[0]
    assert not validate_cards([dict(raw, quote="2 dni")], "do 2  dni.")[0]


def test_correct_area_link_synonym_and_protect_target_version():
    events = []
    raw = {"category": "RULE",
           "area": "ANALYSIS", "topic": "max_response_time", "status": "DECLARED",
           "target_id": 0, "recommendation": "Potwierdź SLA", "text": "2 dni",
           "impact": "KPI", "conflict": False}
    items, warnings = validate_cards([raw], "Odpowiedź w 2 dni")
    assert not warnings
    card, = prepare(events, items)
    approve = {"action": "APPROVE", "text": None, "proposal_id": card["id"]}
    resolve([{"proposals": [card]}], events, dict(approve, area="PROCESS", topic="Czas odpowiedzi",
            target_id=0, target_version=0), {"state_version": 3})
    assert events[0]["entry_id"] == 3 and "recommendation" not in events[0]
    assert card["recommendation"] and card["quote"] == "Odpowiedź w 2 dni"
    change = dict(raw, text="5 dni", topic="Limit", area="PROCESS", target_id=3)
    memory = json.loads(decision_context(events))
    items, warnings = validate_cards([change], "5 dni", memory)
    assert not warnings
    linked, = prepare(events, items)
    assert linked["topic"] == "Czas odpowiedzi" and linked["previous"]["text"] == "2 dni"
    assert not validate_cards([dict(change, target_id=99)], "5 dni", memory)[0]
    manual, = prepare(events, validate_cards([dict(change, target_id=0)], "5 dni")[0])
    turns = [{"proposals": [manual, linked]}]
    action = dict(approve, proposal_id=manual["id"], target_id=3, target_version=3)
    with pytest.raises(WorkflowConflict):
        resolve(turns, events, dict(action, target_version=2), {"state_version": 5})
    resolve(turns, events, action, {"state_version": 5})
    assert events[-1]["entry_id"] == 3
    assert list(json.loads(decision_context(events))["PROCESS"]) == ["Czas odpowiedzi"]
    with pytest.raises(WorkflowConflict):
        resolve(turns, events, dict(approve, proposal_id=linked["id"]), {"state_version": 6})


def test_dr07_same_name_never_authorizes_replacement():
    events = [{"topic": "Business Context", "area": "ANALYSIS", "text": "Obsługa reklamacji",
               "status": "OPEN", "state_version": 3}]
    raw = {"category": "RULE",
           "area": "ANALYSIS", "topic": "Business Context", "status": "OPEN", "target_id": 0,
           "recommendation": "", "text": "2 dni", "impact": "KPI",
           "conflict": False}
    card, = prepare(events, validate_cards([raw], "2 dni")[0])
    assert card["model_target_id"] == 0 and card["match"] == "TOPIC"
    turns = [{"proposals": [card]}]
    action = {"proposal_id": card["id"], "action": "APPROVE", "text": None}
    with pytest.raises(WorkflowPolicyError):
        resolve(turns, events, action, {"state_version": 5})
    with pytest.raises(WorkflowConflict):
        resolve(turns, events, dict(action, target_id=0, target_version=0,
                topic="Business Context", area="ANALYSIS"), {"state_version": 5})
    resolve(turns, events, dict(action, target_id=0, target_version=0,
            topic="Czas odpowiedzi", area="PROCESS"), {"state_version": 5})
    assert events[0]["text"] == "Obsługa reklamacji"
    assert events[1]["category"] == "RULE" and events[1]["entry_id"] == 5


def test_dr07_separate_facts_then_explicit_model_match():
    events = []
    raw = {"area": "ANALYSIS", "category": "NEED", "topic": "Cel", "status": "DECLARED",
           "target_id": 0, "recommendation": "", "text": "Obsługa reklamacji",
           "impact": "Weryfikacja", "conflict": False}
    facts = [raw, dict(raw, category="CONSTRAINT", topic="deadline", text="6 tygodni"),
             dict(raw, category="FACT", area="PROCESS", topic="Kanał", text="E-mail"),
             dict(raw, category="PROBLEM", area="PROCESS", topic="Opóźnienie", text="Wpływ na KPI")]
    cards = prepare(events, validate_cards(facts, "Reklamacje, 6 tygodni, e-mail i KPI")[0])
    assert len(cards) == 4
    for version, card in enumerate(cards, 3):
        resolve([{"proposals": cards}], events, {"proposal_id": card["id"], "action": "APPROVE",
                "text": None}, {"state_version": version})
    rule = dict(raw, category="RULE", area="PROCESS", topic="Czas odpowiedzi", text="2 dni")
    card, = prepare(events, validate_cards([rule], "2 dni")[0])
    resolve([{"proposals": [card]}], events, {"proposal_id": card["id"], "action": "APPROVE",
            "text": None}, {"state_version": 8})
    memory = json.loads(decision_context(events))
    assert len(memory["ANALYSIS"]) == 2 and len(memory["PROCESS"]) == 3
    change = dict(rule, target_id=8, text="5 dni", topic="Termin reakcji")
    card, = prepare(events, validate_cards([change], "5 dni", memory)[0])
    assert card["match"] == "MODEL" and card["model_topic"] == "Termin reakcji"
    assert card["topic"] == "Czas odpowiedzi" and card["model_target_id"] == 8
    resolve([{"proposals": [card]}], events, {"proposal_id": card["id"], "action": "REJECT",
            "text": None}, {"state_version": 10})
    assert json.loads(decision_context(events)) == memory


def test_extra_cards_have_distinct_limit_warning():
    raw = {"category": "RULE", "area": "PROCESS", "status": "OPEN", "target_id": 0,
           "recommendation": "", "text": "2 dni", "impact": "KPI", "conflict": False}
    cards, warnings = validate_cards([dict(raw, topic=f"Temat {i}") for i in range(5)], "2 dni")
    assert len(cards) == 4
    assert warnings == ("PROPOSAL_LIMIT_EXCEEDED",)
