"""K-D application tests with v2 enabled only by a scoped test override."""
import json
from copy import deepcopy

import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.knowledge_v2 import parse_assertion
from app.agent.knowledge_v2_integration import apply_v2
from app.agent.trial_memory import decision_context, project_context, register
from app.agent.trial_proposals import prepare, save_entry, validate_cards
from app.config import settings
from test_knowledge_policy import context, evidence

CRM = "Konsultant rejestruje zgłoszenie w CRM."
CHANNEL = "Kanał zgłoszenia to e-mail."
ALIAS = "Kanał zgłoszenia to poczta elektroniczna."
QUESTION = "Nie ustalono identyfikatora zgłoszenia."
HYPOTHESIS = "Przyczyna opóźnień może wynikać z obciążenia zespołu."


def proposal(text, *, status=None, category=None):
    typed = parse_assertion(text)
    raw = {"area": "PROCESS", "category": category or typed.category,
           "status": status or ("OPEN" if typed.modality == "UNKNOWN" else typed.modality),
           "topic": typed.topic, "text": text, "target_id": 0, "recommendation": "",
           "conflict": False, "impact": "Test"}
    cards, warnings = validate_cards([raw], text)
    assert not warnings
    return prepare([], cards)[0]


def run(snapshot, text, version=4, source_id="turn-1"):
    card = proposal(text)
    stamp = {"state_version": version+1, "operation_id": "op-"+str(version),
             "at": "now", "author": "analyst"}
    applied = apply_v2(snapshot, card, context(state_version=version, expected_version=version),
                       evidence(text=text, source_id=source_id), stamp)
    return applied, card


@pytest.fixture(autouse=True)
def version(monkeypatch):
    monkeypatch.setattr(settings, "knowledge_policy_version", "v2")


def test_typed_prior_no_global_block_and_conflicting_update_kept():
    state = {"memory_events": []}
    assert run(state, "Pracownik przyjmuje reklamację w systemie obsługi.")[0]
    assert run(state, CRM, 5)[0]
    before = deepcopy(state)
    okay, card = run(state, "Konsultant rejestruje zgłoszenie w ERP.", 6)
    assert not okay
    assert card["knowledge_review_reason"] == "IDENTITY_OR_CONFLICT_REVIEW"
    assert state == before


def test_semantic_alias_links_without_replacing_original():
    state = {"memory_events": []}
    assert run(state, CHANNEL)[0]
    before = deepcopy(state["memory_events"][0])
    applied, card = run(state, ALIAS, 5, "turn-2")
    assert applied and card["resolution"]["action"] == "AUTO_LINK"
    first, last = state["memory_events"]
    assert first == before
    assert last["text"] == before["text"] and last["entry_id"] == before["entry_id"]
    assert last["knowledge_policy"] == before["knowledge_policy"]
    assert last["evidence_associations"][0]["assertion_text"] == ALIAS


def test_uncertainty_is_working_only_and_conflict_visible():
    state = {"memory_events": []}
    assert run(state, QUESTION)[0]
    assert run(state, HYPOTHESIS, 5)[0]
    events = state["memory_events"]
    assert [event["status"] for event in events] == ["OPEN", "HYPOTHESIS"]
    assert all(event["knowledge_policy"]["allowed_uses"] == ["WORKING_CONTEXT"]
               for event in events)
    assert not run(state, "Zgłoszenie otrzymuje numer.", 6)[0]


def test_unknown_legacy_and_rejected_identity_still_block():
    legacy = {"area": "LEGACY", "topic": "old", "text": "System nieznany.",
              "status": "DECLARED", "state_version": 1}
    state = {"memory_events": [legacy]}
    assert not run(state, CRM)[0]
    rejected = proposal(CHANNEL)
    rejected["resolution"] = {"action": "REJECT"}
    state = {"memory_events": [], "turns": [{"proposals": [rejected]}]}
    assert not run(state, ALIAS)[0]


def test_context_separate_from_canonical_register_and_explicit_references():
    events = []
    for i in range(30):
        save_entry(events, {"area": "ANALYSIS", "topic": f"Pole {i}",
                            "text": f"Opis pola {i} " + "x"*160, "status": "DECLARED"},
                   {"state_version": i+1})
    canonical = decision_context(events)
    assert len(canonical) > 4000
    projection, coverage = project_context(events, "1@1", 30)
    assert len(projection) <= 4000
    assert coverage["total"] == 30 and coverage["omitted"] > 0
    assert json.loads(projection)["ANALYSIS"]["Pole 0"]["entry_id"] == 1
    assert len(register(events)) == 30
    assert decision_context(events) == canonical
    with pytest.raises(WorkflowPolicyError):
        project_context(events, "1@99", 30)


def test_mandatory_context_overflow_fails_closed():
    events = []
    for i in range(12):
        save_entry(events, {"area": "ANALYSIS", "topic": f"Decision {i}",
                            "text": "x"*500, "status": "DECISION"}, {"state_version": i+1})
    with pytest.raises(WorkflowPolicyError):
        project_context(events, "Pytanie", 12)
