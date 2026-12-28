"""Frozen KD policy examples, with generated adverse source permutations."""
from dataclasses import replace

import pytest
from app.agent.knowledge_policy import (
    Action,
    Claim,
    Context,
    Decision,
    Evidence,
    Operation,
    Use,
    read_dimensions,
)
from app.agent.knowledge_v2 import (
    Relation,
    admit_metadata,
    compare_identity,
    evaluate_v2,
    parse_assertion,
    source_spans,
)
from app.config import Settings
from pydantic import ValidationError

CRM = "Konsultant rejestruje zgłoszenie w CRM."
ERP = "Konsultant rejestruje zgłoszenie w ERP."
CHANNEL = "Kanał zgłoszenia to e-mail."
ALIAS = "Kanał zgłoszenia to poczta elektroniczna."
QUESTION = "Nie ustalono identyfikatora zgłoszenia."
HYPOTHESIS = "Przyczyna opóźnień może wynikać z obciążenia zespołu."
CTX = Context("p", "a", 4, 4, True, False)


def op(text=CRM, category="FACT", modality="DECLARED"):
    return Operation(Action.ADMIT, Claim("PROCESS", "model topic", text, category, modality),
                     Evidence("p", "a", "turn", "5", "message", text, "ANALYST", True))


@pytest.mark.parametrize("text,status,category,uses", [
    (CRM, "DECLARED", "FACT", (Use.WORKING_CONTEXT, Use.DRAFT_ARTIFACT)),
    (CHANNEL, "DECLARED", "FACT", (Use.WORKING_CONTEXT, Use.DRAFT_ARTIFACT)),
    ("Pracownik przyjmuje reklamację w systemie obsługi.", "DECLARED", "FACT",
     (Use.WORKING_CONTEXT, Use.DRAFT_ARTIFACT)),
    (QUESTION, "UNKNOWN", "QUESTION", (Use.WORKING_CONTEXT,)),
    (HYPOTHESIS, "HYPOTHESIS", "PROBLEM", (Use.WORKING_CONTEXT,)),
])
def test_sourced_working_intake(text, status, category, uses):
    operation = op(text, category, status)
    result = evaluate_v2(CTX, operation)
    assert result.decision == Decision.ALLOW_OPERATIONAL
    assert result.uses == uses
    metadata = admit_metadata(CTX, operation, "op")
    legacy_status = "OPEN" if status == "UNKNOWN" else status
    event = {"status": legacy_status, "category": category, "area": "PROCESS",
             "text": text, "knowledge_policy": metadata}
    assert read_dimensions(event)["epistemic_state"] == status
    assert read_dimensions(event)["disposition"] == "OPERATIONAL"
    assert metadata["source_ref"]["source_id"] == "turn"
    assert metadata["allowed_uses"] == list(uses)
    for changes in ({"schema_version": 3}, {"allowed_uses": ["FORMAL_GATE"]},
                    {"epistemic_state": "VERIFIED"}, {"actor_type": "HUMAN"}):
        with pytest.raises(ValueError):
            read_dimensions(event | {"knowledge_policy": metadata | changes})


def test_typed_relation_not_model_topic():
    assert compare_identity(parse_assertion(CRM), parse_assertion(ERP)) == Relation.CONFLICT
    assert compare_identity(parse_assertion(CHANNEL), parse_assertion(ALIAS)) == Relation.EQUIVALENT
    assert compare_identity(parse_assertion(CRM), parse_assertion(CHANNEL)) == Relation.INDEPENDENT
    assert compare_identity(parse_assertion(CRM), None) == Relation.UNKNOWN
    assert compare_identity(parse_assertion(CRM), parse_assertion(
        "Operator rejestruje zgłoszenie w CRM."
    )) == Relation.UNKNOWN  # Role qualifier cannot be silently merged.
    assert compare_identity(parse_assertion(QUESTION), parse_assertion(
        "Zgłoszenie otrzymuje numer."
    )) == Relation.CONFLICT


@pytest.mark.parametrize("prefix", ["Nie jest prawdą, że ", "Przykład: ", "Czy ",
                                     "Jeżeli ", "W 2025 r. ", "Polecenie: "])
@pytest.mark.parametrize("text", [CRM, CHANNEL])
def test_negated_quoted_temporal_or_instruction_not_admitted(prefix, text):
    assert parse_assertion(prefix + text) is None
    assert evaluate_v2(CTX, op(prefix + text)).decision != Decision.ALLOW_OPERATIONAL


def test_span_whole_line_and_mixed_context():
    source = CRM + "\n  " + CHANNEL + "\n"
    spans = source_spans(source)
    assert len(spans) == 2
    assert all(source[s.offset:s.offset + len(s.text)] == s.text for s in spans)
    assert not source_spans("Przykład:\n" + CRM)
    assert not source_spans(CRM + "\nNie dotyczy CRM.")
    assert not source_spans(CRM + "\n" + ERP)
    assert not source_spans(CRM + "\n" + CRM)


def test_scope_and_reservation():
    operation = op()
    for changes in ({"authorized": False}, {"completed": True}, {"expected_version": 3}):
        assert evaluate_v2(replace(CTX, **changes), operation).decision == Decision.DENY
    for changes in ({"stale": True}, {"resolved": False}, {"project_id": "other"},
                    {"analysis_id": "other"}, {"text": "CRM"}):
        assert evaluate_v2(CTX, replace(operation, evidence=replace(
            operation.evidence, **changes
        ))).decision != Decision.ALLOW_OPERATIONAL
    for changes in ({"material": True}, {"conflict": True}, {"rejected_before": True},
                    {"category": "DECISION"}, {"modality": "VERIFIED"}):
        assert evaluate_v2(CTX, replace(operation, claim=replace(
            operation.claim, **changes
        ))).decision != Decision.ALLOW_OPERATIONAL
    for action in (Action.GATE_OVERRIDE, Action.DELETE_HISTORY, Action.CHANGE_PROFILE,
                   Action.RESOLVE_CONFLICT, Action.REPLACE, Action.HUMAN_CONFIRM):
        assert evaluate_v2(CTX, replace(operation, action=action)).decision not in (
            Decision.ALLOW_OPERATIONAL, Decision.ALLOW_NONDESTRUCTIVE,
        )


def test_configuration_default_and_invalid(monkeypatch):
    name = "PPAASS_KNOWLEDGE_POLICY_VERSION"
    monkeypatch.delenv(name, raising=False)
    assert Settings(_env_file=None).knowledge_policy_version == "v1"
    for value in ("", "v3", "full_autonomy"):
        monkeypatch.setenv(name, value)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)


def test_variants_and_overlapping_slots():
    a = parse_assertion("W wariancie A: " + CRM)
    b = parse_assertion("W wariancie B: " + ERP)
    assert a and b and a.topic != b.topic
    assert compare_identity(a, b) == Relation.INDEPENDENT
    assert compare_identity(a, parse_assertion(CRM)) == Relation.UNKNOWN
    assert compare_identity(parse_assertion(CHANNEL), parse_assertion(
        "Wejście zgłoszenia to formularz."
    )) == Relation.UNKNOWN


def test_v2_mock_opt_in_and_fail_closed(monkeypatch, tmp_path):
    monkeypatch.setenv("PPAASS_KNOWLEDGE_POLICY_VERSION", "v2")
    monkeypatch.setenv("PPAASS_AI_MODE", "mock")
    monkeypatch.setenv("PPAASS_AI_LIVE_AUTHORIZED", "false")
    config = Settings(_env_file=None)
    assert config.knowledge_policy_version == "v2"
    assert config.knowledge_mode_compatible
    for changes in ({"ai_mode": "live"}, {"ai_mode": "unknown"},
                    {"ai_live_authorized": True}):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, **changes)
    monkeypatch.delenv("PPAASS_KNOWLEDGE_POLICY_VERSION")
    env = tmp_path / ".env"
    env.write_text("PPAASS_KNOWLEDGE_POLICY_VERSION=v2\n", encoding="utf-8")
    assert Settings(_env_file=env).knowledge_policy_version == "v2"
    monkeypatch.setenv("PPAASS_KNOWLEDGE_POLICY_VERSION", "v1")
    assert Settings(_env_file=env).knowledge_policy_version == "v1"


def test_v2_live_dispatch_guard_even_after_in_process_mutation():
    from app.ai.configuration import live_task
    from app.ai.gateway import AIError

    config = Settings(_env_file=None, knowledge_policy_version="v2",
                      ai_mode="mock", ai_live_authorized=False)
    # Defense in depth: no provider task even if test/operator code mutates settings.
    config.ai_mode = "live"
    config.ai_live_authorized = True
    config.ai_data_class = "synthetic"
    config.openai_api_key = "offline-test-only"
    for task in ("COACH", "EXTRACTOR", "QUALITY_REVIEW"):
        with pytest.raises(AIError) as error:
            live_task(config, task)
        assert error.value.code == "AI_NOT_CONFIGURED"
