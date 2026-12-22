import json

import pytest
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.trial_memory import decision_context
from app.agent.trial_proposals import prepare, resolve, save_entry, validate_cards


def test_separate_registers_and_legacy_entries():
    events = [{"topic": "deadline", "text": "6 tygodni", "status": "DECISION", "state_version": 1},
              {"topic": "analyst_memory", "text": "5 dni", "status": "OPEN", "state_version": 2}]
    raw = {"area": "PROCESS", "topic": "deadline", "status": "DECLARED", "target_id": 0,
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
    raw = {"area": "PROCESS", "topic": "Termin", "status": "OPEN", "target_id": 0,
           "recommendation": "",
           "text": "2 dni", "impact": "KPI", "conflict": False}
    assert validate_cards([raw], "x"*4000)[0][0].quote == "x"*4000
    assert not validate_cards([raw], "x"*4001)[0]
    assert not validate_cards([dict(raw, topic="Analyst_Memory")], "2 dni")[0]
    assert not validate_cards([dict(raw, quote="2 dni")], "do 2  dni.")[0]


def test_correct_area_link_synonym_and_protect_target_version():
    events = []
    raw = {"area": "ANALYSIS", "topic": "max_response_time", "status": "DECLARED",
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
