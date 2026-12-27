"""K-B.2a: application policy boundary, independent of provider."""
from copy import deepcopy

import pytest
from app.agent.knowledge_integration import apply_admission, routine_slot
from app.agent.knowledge_policy import Context, Evidence
from app.agent.trial_memory import decision_context
from app.agent.trial_proposals import prepare, validate_cards

TEXT = "Konsultant rejestruje zgłoszenie w CRM."


def card(text=TEXT, **changes):
    raw = {"area": "PROCESS", "category": "FACT", "status": "DECLARED",
           "topic": "Dowolna nazwa AI", "text": text, "target_id": 0,
           "recommendation": "", "conflict": False, "impact": "Opis procesu"}
    raw.update(changes)
    proposals, warnings = validate_cards([raw], text)
    assert not warnings
    return prepare([], proposals)[0]


def run(snapshot, item, version=4, **changes):
    ctx = Context("p", "a", version, version, True, False)
    evidence = Evidence("p", "a", "turn-1", "5", "message", item["quote"],
                        "ANALYST", True)
    evidence = Evidence(**(evidence.__dict__ | changes))
    stamp = {"state_version": version + 1, "operation_id": "op", "author": "analyst", "at": "now"}
    return apply_admission(snapshot, item, ctx, evidence, stamp)


def test_admission_is_operational_auditable_and_does_not_confirm_scope():
    snapshot = {"scope": {"roles": {"status": "DRAFT"}}, "memory_events": []}
    item = card()
    assert run(snapshot, item)
    event, = snapshot["memory_events"]
    assert event["status"] == "DECLARED"
    assert event["entry_id"] == 5
    assert event["topic"] == routine_slot(TEXT)
    assert event["knowledge_policy"]["actor_type"] == "POLICY"
    assert event["knowledge_policy"]["source_ref"]["source_id"] == "turn-1"
    assert item["resolution"]["actor_type"] == "POLICY"
    assert snapshot["scope"]["roles"]["status"] == "DRAFT"
    assert '"status":"DECLARED"' in decision_context(snapshot["memory_events"])


@pytest.mark.parametrize("old", [
    "Konsultant rejestruje zgłoszenie w ERP.",
    "Rejestracja odbywa się poza CRM.",
    "Kanał reklamacji jest nieustalony.",
])
def test_full_register_uncertain_or_conflicting_identity_defers(old):
    snapshot = {"memory_events": [{"area": "PROCESS", "topic": "Inny temat",
                                   "text": old, "status": "DECLARED", "state_version": 2}]}
    original = deepcopy(snapshot)
    item = card()
    assert not run(snapshot, item)
    assert snapshot == original
    assert item["resolution"] is None


def test_rejected_claim_never_resurrected_under_synonym():
    old = card()
    old["resolution"] = {"action": "REJECT"}
    snapshot = {"turns": [{"proposals": [old]}], "memory_events": []}
    item = card(topic="Inna nazwa")
    assert not run(snapshot, item)
    assert not snapshot["memory_events"]


def test_one_event_per_version_and_budget_guard():
    snapshot = {"memory_events": []}
    assert run(snapshot, card())
    assert not run(snapshot, card("Zgłoszenie otrzymuje numer."))
    assert len(snapshot["memory_events"]) == 1
    snapshot = {"memory_events": [
        {"area": "ANALYSIS", "topic": str(i), "text": "a" * 500, "status": "DECLARED",
         "state_version": i + 1} for i in range(7)
    ]}
    original = deepcopy(snapshot)
    item = card()
    assert not run(snapshot, item, version=20)
    assert item["knowledge_review_reason"] == "REGISTER_POLICY_REVIEW"
    assert snapshot == original


@pytest.mark.parametrize("changes", [
    {"text": "Pytanie: " + TEXT}, {"stale": True}, {"project_id": "other"},
])
def test_bad_source_never_writes(changes):
    snapshot = {"memory_events": []}
    assert not run(snapshot, card(), **changes)
    assert not snapshot["memory_events"]


def test_pending_conflict_in_other_card_defers():
    pending = card("Konsultant rejestruje zgłoszenie w ERP.")
    snapshot = {"turns": [{"proposals": [pending]}], "memory_events": []}
    assert not run(snapshot, card())
    assert not snapshot["memory_events"]
