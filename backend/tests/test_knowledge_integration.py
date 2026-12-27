"""K-B.2: application policy boundary, independent of provider."""
from copy import deepcopy

import pytest
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.knowledge_integration import apply_admission, routine_slot, routine_spans
from app.agent.knowledge_policy import Context, Evidence
from app.agent.knowledge_review import (
    confirm_entries,
    defer_proposals,
    parse_confirmation,
    parse_deferral,
)
from app.agent.trial_memory import decision_context, register
from app.agent.trial_proposals import prepare, restore, save_entry, validate_cards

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


def test_multiple_entries_share_revision_but_not_identity():
    snapshot = {"memory_events": []}
    assert run(snapshot, card())
    assert run(snapshot, card("Zgłoszenie otrzymuje numer."))
    events = snapshot["memory_events"]
    assert [e["state_version"] for e in events] == [5, 5]
    assert len({e["entry_id"] for e in events}) == 2
    assert len({e["entry_id"] for e in register(events).values()}) == 2
    with pytest.raises(WorkflowConflict):
        restore(events, 5, {"state_version": 6})
    first, second = events
    restore(events, 5, {"state_version": 6}, entry_id=second["entry_id"])
    assert events[-1]["text"] == second["text"]
    assert events[-1]["entry_id"] == second["entry_id"]
    assert events[-1]["knowledge_policy"] == second["knowledge_policy"]
    save_entry(events, {"area": "ANALYSIS", "topic": "deadline", "text": "3 tygodnie",
                        "status": "DECLARED"}, {"state_version": 7})
    assert events[-1]["entry_id"] not in (first["entry_id"], second["entry_id"])


def test_budget_guard():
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


def test_exact_duplicate_adds_evidence_without_changing_disposition():
    snapshot = {"memory_events": []}
    first = card()
    assert run(snapshot, first)
    event = deepcopy(snapshot["memory_events"][0])
    duplicate = card(topic="Inna nazwa")
    assert run(snapshot, duplicate, version=5, source_id="turn-2")
    current = snapshot["memory_events"][-1]
    assert current["entry_id"] == event["entry_id"]
    assert current["knowledge_policy"] == event["knowledge_policy"]
    assert current["status"] == "DECLARED"
    assert current["evidence_associations"][0]["source_ref"]["source_id"] == "turn-2"
    assert duplicate["resolution"]["action"] == "AUTO_LINK"
    assert snapshot["memory_events"][0] == event


@pytest.mark.parametrize("text", [
    "Przykład:\n" + TEXT,
    TEXT + "\nNie dotyczy CRM.",
    TEXT + "\nKonsultant rejestruje zgłoszenie w ERP.",
])
def test_mixed_or_conflicting_source_has_no_eligible_spans(text):
    assert not routine_spans(text)


def test_whole_source_with_independent_routine_lines():
    text = TEXT + "\n  Zgłoszenie otrzymuje numer.\n"
    spans = routine_spans(text)
    assert len(spans) == 2
    assert all(text[offset:offset + len(value)] == value for offset, value, _ in spans)


def test_confirmation_command_requires_explicit_pinned_entries():
    assert parse_confirmation("Potwierdzam ustalenia: 5@5, 6@5") == [(5, 5), (6, 5)]
    assert parse_confirmation("Potwierdzam ustalenie: 5@5") == [(5, 5)]
    for text in ("OK", "tak", "Nie potwierdzam ustalenia: 5@5",
                 'Powiedział: "Potwierdzam ustalenie: 5@5"'):
        assert parse_confirmation(text) is None
    for text in ("Potwierdzam ustalenie: 5", "Potwierdzam ustalenia: 5@5, 5@5",
                 "Potwierdzam ustalenie: 5@5, 6@5"):
        with pytest.raises(WorkflowPolicyError):
            parse_confirmation(text)


def test_batch_confirmation_is_atomic_and_retains_evidence():
    snapshot = {"memory_events": []}
    assert run(snapshot, card())
    assert run(snapshot, card("Zgłoszenie otrzymuje numer."))
    original = deepcopy(snapshot["memory_events"])
    a, b = original
    stamp = {"state_version": 6, "author": "analyst", "operation_id": "confirm", "at": "now"}
    scope = {"project_id": "p", "analysis_id": "a", "source_current": lambda entry: True}
    with pytest.raises(WorkflowConflict):
        confirm_entries(snapshot, [(a["entry_id"], 5), (b["entry_id"], 4)],
                        stamp, "turn-confirm", **scope)
    assert snapshot["memory_events"] == original
    assert confirm_entries(
        snapshot, [(a["entry_id"], 5), (b["entry_id"], 5)], stamp, "turn-confirm", **scope
    ) == 2
    latest = list(register(snapshot["memory_events"]).values())
    assert all(e["status"] == "CONFIRMED" for e in latest)
    for old, new in zip(original, latest, strict=True):
        assert old["entry_id"] == new["entry_id"]
        assert "knowledge_policy" not in new
        assert new["human_confirmation"]["actor_type"] == "HUMAN"
        assert new["human_confirmation"]["source_ref"] == old["knowledge_policy"]["source_ref"]
        assert new["human_confirmation"]["turn_id"] == "turn-confirm"
    assert snapshot["memory_events"][:2] == original


def test_deferral_batch_is_atomic_and_does_not_resolve_proposals():
    first, second = card(), card("Zgłoszenie otrzymuje numer.")
    snapshot = {"turns": [{"state_version": 4, "proposals": [first, second]}]}
    stamp = {"state_version": 5, "author": "analyst", "operation_id": "defer", "at": "now"}
    command = f"Odłóż propozycje: {first['id']}@4, {second['id']}@4"
    refs = parse_deferral(command)
    assert refs == [(first["id"], 4), (second["id"], 4)]
    before = deepcopy(snapshot)
    with pytest.raises(WorkflowConflict):
        defer_proposals(snapshot, [(first["id"], 4), (second["id"], 3)], stamp, "defer-turn")
    assert snapshot == before
    assert defer_proposals(snapshot, refs, stamp, "defer-turn") == 2
    for item in (first, second):
        assert item["resolution"] is None
        assert item["knowledge_review"]["disposition"] == "DEFERRED"
        assert item["knowledge_review"]["actor_type"] == "HUMAN"
    assert not snapshot.get("memory_events")
