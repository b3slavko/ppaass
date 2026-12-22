import json

import pytest
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.trial_memory import decision_context
from app.agent.trial_proposals import prepare, resolve, save_entry, validate_cards


def test_separate_registers_and_legacy_entries():
    events = [{"topic": "deadline", "text": "6 tygodni", "status": "DECISION", "state_version": 1},
              {"topic": "analyst_memory", "text": "5 dni", "status": "OPEN", "state_version": 2}]
    raw = {"area": "PROCESS", "topic": "deadline", "status": "DECLARED", "quote": "",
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
    raw = {"area": "PROCESS", "topic": "Termin", "status": "OPEN", "quote": "",
           "text": "2 dni", "impact": "KPI", "conflict": False}
    assert validate_cards([raw], "x"*500)[0][0].quote == "x"*500
    assert not validate_cards([raw], "x"*501)[0]
    assert not validate_cards([dict(raw, topic="Analyst_Memory")], "2 dni")[0]
    assert validate_cards([dict(raw, quote="2 dni")], "do 2  dni.")[0][0].quote == "2  dni"
