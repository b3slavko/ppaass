"""Advisory relation and governance projection never grants authority."""
import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.knowledge_capture import Candidate, Source, capture_batch, read_capture
from app.agent.knowledge_policy import Context
from app.agent.knowledge_reasoning import observation_context, observation_view

PROJECT, ANALYSIS = "p", "a"


def add(snapshot, version, text, topic="Kanał", category="FACT", status="DECLARED"):
    ident = f"turn-{version}"
    card = Candidate(f"card-{version}", topic, text, "PROCESS", category, status)
    source = Source(PROJECT, ANALYSIS, ident, str(version), "ANALYST_TURN", text,
                    actor_ref="analyst")
    turn = {"id": ident, "state_version": version, "message": text,
            "proposals": [{"id": card.proposal_id, "text": text, "topic": topic,
                           "area": "PROCESS", "category": category, "status": status,
                           "resolution": None}]}
    staged = {**snapshot, "turns": [*snapshot.get("turns", []), turn]}
    return capture_batch(staged, Context(PROJECT, ANALYSIS, version-1, version-1, True, False),
                         source, (card,), {"state_version": version, "operation_id": ident,
                                          "at": "now"})


def test_typed_conflict_and_alias_relations_are_advisory():
    snapshot = add({}, 2, "Kanał zgłoszenia to e-mail.")
    snapshot = add(snapshot, 3, "Kanał zgłoszenia to poczta elektroniczna.")
    snapshot = add(snapshot, 4, "Kanał zgłoszenia to telefon.")
    relations = snapshot["knowledge_capture"]["relations"]
    assert {r["kind"] for r in relations} == {"POSSIBLE_DUPLICATE", "POSSIBLE_CONFLICT"}
    assert len(relations) == 3
    view = observation_view(snapshot, PROJECT, ANALYSIS)
    assert all(row["review_required"] for row in view["observations"])
    assert all(r["status"] == "ACTIVE" for r in view["relations"])
    assert not snapshot.get("memory_events")
    context, coverage = observation_context(snapshot, PROJECT, ANALYSIS, "kanał", 1500)
    assert context == "" and coverage["selected"] == 0


def test_freeform_same_topic_is_possible_conflict_not_equivalence():
    snapshot = add({}, 2, "Pracownik przyjmuje zwrot sprzętu.", "Zwrot")
    snapshot = add(snapshot, 3, "Pracownik odsyła paczkę do magazynu.", "Zwrot")
    relation, = snapshot["knowledge_capture"]["relations"]
    assert relation["kind"] == "POSSIBLE_CONFLICT"
    assert relation["reason"] == "SAME_TOPIC_DIFFERENT_TEXT"
    assert len(read_capture(snapshot, PROJECT, ANALYSIS)) == 2


def test_context_verifies_turn_and_excludes_rejected_and_linked():
    snapshot = add({}, 2, "Pracownik przyjmuje zwrot sprzętu.", "Zwrot")
    context, coverage = observation_context(snapshot, PROJECT, ANALYSIS, "zwrot", 1500)
    assert "INVESTIGATIVE_ONLY" in context and "Pracownik przyjmuje" in context
    assert coverage["selected"] == 1
    card = snapshot["turns"][0]["proposals"][0]
    card["resolution"] = {"action": "REJECT", "state_version": 3, "author": "analyst"}
    assert observation_context(snapshot, PROJECT, ANALYSIS, "", 1500)[0] == ""
    assert observation_view(snapshot, PROJECT, ANALYSIS)["observations"][0]["review_state"] == (
        "REJECTED")
    card["resolution"] = {"action": "APPROVE", "state_version": 3, "author": "analyst"}
    snapshot["memory_events"] = [{"entry_id": 3, "state_version": 3,
                                  "proposal_id": card["id"], "area": "PROCESS",
                                  "topic": card["topic"], "text": card["text"],
                                  "status": "DECLARED"}]
    row, = observation_view(snapshot, PROJECT, ANALYSIS)["observations"]
    assert row["register_ref"] == {"entry_id": 3, "revision": 3}
    assert observation_context(snapshot, PROJECT, ANALYSIS, "", 1500)[0] == ""
    card["resolution"] = None
    snapshot["turns"][0]["message"] = "Inne źródło."
    assert observation_context(snapshot, PROJECT, ANALYSIS, "", 1500)[0] == ""


def test_relation_tamper_fails_closed():
    snapshot = add({}, 2, "Kanał zgłoszenia to e-mail.")
    snapshot = add(snapshot, 3, "Kanał zgłoszenia to telefon.")
    snapshot["knowledge_capture"]["relations"][0]["right_revision"] = 99
    with pytest.raises(WorkflowPolicyError):
        read_capture(snapshot, PROJECT, ANALYSIS)


def test_context_budget_and_missing_source():
    snapshot = add({}, 2, "Pracownik przyjmuje zwrot sprzętu.", "Zwrot")
    context, coverage = observation_context(snapshot, PROJECT, ANALYSIS, "", 1)
    assert context == "" and coverage["omitted"] == 1
    snapshot["turns"] = []
    assert observation_context(snapshot, PROJECT, ANALYSIS, "", 1500)[0] == ""
