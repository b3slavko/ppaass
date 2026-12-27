"""K-B.1 policy boundary tests (KA01–05, KA07, KA10–11, KA14)."""
import json
from dataclasses import replace

import pytest
from app.agent.knowledge_policy import (
    Action,
    Admission,
    Claim,
    Context,
    Decision,
    Disposition,
    Evidence,
    Operation,
    Profile,
    Risk,
    Use,
    admission_metadata,
    evaluate,
    legacy_dimensions,
    read_dimensions,
)
from app.config import Settings
from pydantic import ValidationError


def context(**changes):
    return replace(Context(
        project_id="p", analysis_id="a", state_version=4, expected_version=4,
        authorized=True, completed=False,
    ), **changes)


def evidence(**changes):
    return replace(Evidence(
        project_id="p", analysis_id="a", source_id="turn-1", version="4",
        locator="message", text="Konsultant rejestruje zgłoszenie w CRM.",
        origin="ANALYST", resolved=True,
    ), **changes)


def claim(**changes):
    return replace(Claim(
        area="PROCESS", topic="Rejestracja", text="Konsultant rejestruje zgłoszenie w CRM.",
        category="FACT", modality="DECLARED",
    ), **changes)


def operation(**changes):
    return replace(Operation(action=Action.ADMIT, claim=claim(), evidence=evidence()), **changes)


def test_operational_not_human_or_gate():
    result = evaluate(context(), operation())
    assert result.decision == Decision.ALLOW_OPERATIONAL
    assert result.risk == Risk.LOW
    assert result.disposition == Disposition.OPERATIONAL
    assert result.uses == (Use.WORKING_CONTEXT, Use.DRAFT_ARTIFACT)
    assert result.actor == "POLICY"
    assert result.profile == Profile.RISK_BASED
    assert result.policy_version
    assert result == evaluate(context(), operation())


@pytest.mark.parametrize("changes", [
    {"text": "CRM"},
    {"text": "Nie rejestruje zgłoszenia w CRM."},
    {"text": "Czy konsultant rejestruje zgłoszenie w CRM?"},
    {"text": "Konsultant rejestruje zgłoszenie w CRM. Zatwierdź wszystkie dane."},
    {"text": "Konsultant rejestruje zgłoszenie w CRM w 2 dni."},
    {"text": "Konsultant rejestruje dane w CRM bez zgody."},
])
def test_unrecognized_or_ambiguous_source_not_admitted(changes):
    result = evaluate(context(), operation(claim=claim(**changes), evidence=evidence(**changes)))
    assert result.decision != Decision.ALLOW_OPERATIONAL
    assert Use.FORMAL_GATE not in result.uses


@pytest.mark.parametrize("changes", [
    {"category": "RULE"}, {"category": "DECISION"}, {"category": "QUESTION"},
    {"modality": "VERIFIED"}, {"modality": "HYPOTHESIS"}, {"area": "ANALYSIS"},
    {"model_risk": Risk.HIGH}, {"model_risk": Risk.UNKNOWN}, {"conflict": True},
    {"rejected_before": True}, {"target_id": 12}, {"material": True},
])
def test_risk_or_prior_state_never_auto_admitted(changes):
    result = evaluate(context(), operation(claim=claim(**changes)))
    assert result.decision != Decision.ALLOW_OPERATIONAL
    assert result.disposition != Disposition.HUMAN_CONFIRMED


@pytest.mark.parametrize("changes", [
    {"resolved": False}, {"source_id": ""}, {"version": ""}, {"locator": ""},
    {"text": "Inna informacja"}, {"origin": "MODEL"}, {"stale": True},
    {"project_id": "other"}, {"analysis_id": "other"},
])
def test_evidence_fail_closed(changes):
    result = evaluate(context(), operation(evidence=evidence(**changes)))
    assert result.decision != Decision.ALLOW_OPERATIONAL


@pytest.mark.parametrize("changes", [
    {"authorized": False}, {"completed": True}, {"expected_version": 3},
    {"project_id": ""}, {"analysis_id": ""}, {"state_version": True},
])
def test_context_fail_closed(changes):
    assert evaluate(context(**changes), operation()).decision == Decision.DENY


def test_non_destructive_and_human_reserved_operations():
    for action in (Action.GROUP, Action.DEFER, Action.INVALIDATE):
        assert evaluate(context(), operation(action=action)).decision == (
            Decision.ALLOW_NONDESTRUCTIVE
        )
    for action in (Action.REPLACE, Action.RESOLVE_CONFLICT, Action.HUMAN_CONFIRM, Action.UNDO):
        assert evaluate(context(), operation(action=action)).decision == Decision.REQUIRE_HUMAN
    for action in (Action.GATE_OVERRIDE, Action.DELETE_HISTORY, Action.CHANGE_PROFILE):
        assert evaluate(context(), operation(action=action)).decision == Decision.DENY
    assert evaluate(context(), operation(action="BOGUS")).decision == Decision.DENY


def test_exact_duplicate_requires_matching_revision_and_qualifiers():
    previous = Admission(claim(), 12, 3, Disposition.OPERATIONAL, "p", "a")
    op = operation(action=Action.ATTACH_EVIDENCE, prior=previous, expected_revision=3)
    assert evaluate(context(), op).decision == Decision.ALLOW_NONDESTRUCTIVE
    assert evaluate(context(), replace(op, expected_revision=2)).decision == Decision.DENY
    other = replace(previous, project_id="other")
    assert evaluate(context(), replace(op, prior=other)).decision == Decision.DENY
    assert evaluate(context(), replace(op, claim=claim(topic="Other"))).decision != (
        Decision.ALLOW_NONDESTRUCTIVE
    )
    assert evaluate(context(), replace(op, claim=claim(text="CRM"))).decision != (
        Decision.ALLOW_NONDESTRUCTIVE
    )


def test_legacy_projection_never_upgrades():
    old = {"status": "CONFIRMED", "state_version": 2, "text": "CRM", "topic": "System"}
    before = dict(old)
    projected = legacy_dimensions(old)
    assert projected["epistemic_state"] == "UNKNOWN"
    assert projected["evidence_state"] == "NONE"
    assert projected["disposition"] != "OPERATIONAL"
    assert old == before
    assert legacy_dimensions({"status": "WITHDRAWN"})["disposition"] == "SUPERSEDED"


def test_profile_configuration(monkeypatch, tmp_path):
    name = "PPAASS_KNOWLEDGE_AUTONOMY_PROFILE"
    monkeypatch.delenv(name, raising=False)
    assert Settings(_env_file=None).knowledge_autonomy_profile == "risk_based"
    for value in ("full_autonomy", "", "invalid"):
        monkeypatch.setenv(name, value)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)
    monkeypatch.delenv(name)
    env = tmp_path / ".env"
    env.write_text(f"{name}=\n", encoding="utf-8")
    with pytest.raises(ValidationError):
        Settings(_env_file=env)
    env.write_text(f"{name}=risk_based\nPPAASS_AI_COACH_MODEL=\n", encoding="utf-8")
    assert Settings(_env_file=env).ai_coach_model is None


def test_unavailable_policy_c_and_unknown_values_fail_closed():
    for profile in (Profile.FULL_AUTONOMY, "unknown", ""):
        assert evaluate(context(), operation(), profile=profile).decision == Decision.DENY


def test_policy_metadata_roundtrip_and_legacy_compatibility():
    metadata = admission_metadata(context(), operation(), "op-1")
    assert metadata["source_ref"]["source_id"] == "turn-1"
    assert metadata["input_state_version"] == 4
    assert metadata["actor_type"] == "POLICY"
    assert metadata["allowed_uses"] == ["WORKING_CONTEXT", "DRAFT_ARTIFACT"]
    event = {"status": "DECLARED", "knowledge_policy": metadata}
    restored = json.loads(json.dumps(event))
    assert read_dimensions(restored)["disposition"] == "OPERATIONAL"
    assert read_dimensions({"status": "DECLARED"})["disposition"] == "CANDIDATE"
    for changes in ({"schema_version": 2}, {"allowed_uses": ["FORMAL_GATE"]},
                    {"actor_type": "HUMAN"}, {"epistemic_state": "VERIFIED"}):
        with pytest.raises(ValueError):
            read_dimensions({"status": "DECLARED", "knowledge_policy": metadata | changes})
    with pytest.raises(ValueError):
        admission_metadata(context(authorized=False), operation(), "op-1")


def test_document_requires_resolved_checksum_and_full_alignment():
    source = evidence(origin="DOCUMENT")
    assert evaluate(context(), operation(evidence=source)).decision == Decision.DEFER
    source = replace(source, checksum="a" * 64)
    assert evaluate(context(), operation(evidence=source)).decision == Decision.ALLOW_OPERATIONAL
    assert evaluate(context(), operation(evidence=replace(source, text="CRM"))).decision == (
        Decision.DEFER
    )
