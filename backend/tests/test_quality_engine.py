import json

import pytest
from app.ai.gateway import AIError, AIGateway, AIResult, TaskModel
from app.quality.normalizer import FindingNormalizer
from app.quality.rules import DeterministicRuleEvaluator, RuleSetRegistry
from app.quality.service import QualityAnalysisService


class FakeAdapter:
    def __init__(self, content=None, error=None):
        self.content, self.error = content, error
        self.calls = 0

    def complete(self, task, system, user, timeout=45):
        self.calls += 1
        self.system = system
        if self.error:
            raise self.error
        return AIResult(
            self.content, "fake", task.model, "p1", "s1", "req-1", 1, {}
        )


def test_rule_outcomes_are_versioned_and_insufficient_is_not_pass():
    assert RuleSetRegistry().resolve()[0].version == "1.0.0"
    outcomes = DeterministicRuleEvaluator().evaluate(
        {"trigger": "customer request"}
    )
    assert outcomes[0].status == "PASS"
    assert all(item.status == "INSUFFICIENT_EVIDENCE" for item in outcomes[1:])


def test_rule_fail_not_applicable_and_unknown_are_distinct():
    outcomes = DeterministicRuleEvaluator().evaluate(
        {"trigger": False, "outcome": "n/a", "roles": "unknown"}
    )
    assert outcomes[0].status == "FAIL"
    assert outcomes[1].status == "NOT_APPLICABLE"
    assert outcomes[2].status == "INSUFFICIENT_EVIDENCE"
    assert outcomes[0].rationale == (
        "Potwierdzone dane nie spełniają reguły dla pola „Zdarzenie uruchamiające”."
    )
    assert outcomes[1].rationale == (
        "Analityk oznaczył pole „Rezultat procesu” jako niedotyczące procesu."
    )
    assert outcomes[2].rationale == "Wartość pola „Role odpowiedzialne” oznaczono jako nieznaną."


def test_finding_normalizer_preserves_candidate_and_checks_exact_evidence():
    raw = {
        "findings": [
            {
                "description": "Approval is unclear",
                "category": "AMBIGUITY",
                "severity": "HIGH",
                "rationale": "No owner is named",
                "confidence": 0.7,
                "evidence_refs": [{"source_id": "d1", "source_version": "v2"}],
            }
        ]
    }
    finding = FindingNormalizer().normalize(raw, {("d1", "v2")})[0]
    assert finding.origin == "LLM_CANDIDATE"
    assert finding.verification_status == "UNVERIFIED_CANDIDATE"
    with pytest.raises(ValueError):
        FindingNormalizer().normalize(raw, {("d1", "v1")})


def test_finding_normalizer_rejects_malformed_and_unsupported():
    with pytest.raises(ValueError):
        FindingNormalizer().normalize({"findings": [{"description": "x"}]}, set())
    with pytest.raises(ValueError):
        FindingNormalizer().normalize(
            {
                "findings": [
                    {
                        "description": "x",
                        "rationale": "y",
                        "category": "MAGIC",
                        "severity": "HIGH",
                    }
                ]
            },
            set(),
        )


def test_gateway_fake_valid_and_failure_are_offline():
    fake = FakeAdapter(json.dumps({"findings": []}))
    task = TaskModel(
        "QUALITY_REVIEW", "fake", "fixture", "https://invalid", "not-a-real-secret"
    )
    result = AIGateway(fake).invoke(task, "system", "synthetic input")
    assert json.loads(result.content) == {"findings": []}
    assert fake.calls == 1
    with pytest.raises(AIError):
        AIGateway(
            FakeAdapter(error=AIError("AI_TIMEOUT", "timeout"))
        ).invoke(task, "s", "u")


def test_quality_service_records_provider_provenance():
    adapter = FakeAdapter(
        json.dumps(
            {
                "findings": [
                    {
                        "description": "Risk",
                        "category": "RISK",
                        "severity": "MEDIUM",
                        "rationale": "Evidence is incomplete",
                        "confidence": 0.5,
                    }
                ]
            }
        )
    )
    task = TaskModel(
        "QUALITY_REVIEW", "fake", "fixture", "https://invalid", "fake"
    )
    assessment = QualityAnalysisService(AIGateway(adapter), task).assess(
        {
            "trigger": "request",
            "outcome": "done",
            "roles": ["analyst"],
            "scope": "start to finish",
        },
        "synthetic context",
        set(),
    )
    assert "Write description, rationale and next_action in Polish" in adapter.system
    assert assessment.provider == "fake"
    assert assessment.findings[0].verification_status == "UNVERIFIED_CANDIDATE"


def test_quality_service_surfaces_refusal_and_malformed_output():
    task = TaskModel(
        "QUALITY_REVIEW", "fake", "fixture", "https://invalid", "fake"
    )
    with pytest.raises(AIError):
        QualityAnalysisService(
            AIGateway(FakeAdapter(error=AIError("AI_REFUSAL", "refused"))), task
        ).assess({}, "synthetic", set())
    with pytest.raises(AIError):
        QualityAnalysisService(
            AIGateway(FakeAdapter("not json")), task
        ).assess({}, "synthetic", set())


@pytest.mark.parametrize("patch,diagnostic", [
    ({"category": "PRIVATE_MODEL_TEXT"}, "QUALITY_INVALID_CATEGORY"),
    ({"severity": "CRITICAL"}, "QUALITY_INVALID_SEVERITY"),
    ({"confidence": True}, "QUALITY_INVALID_CONFIDENCE"),
    ({"confidence": 1.01}, "QUALITY_INVALID_CONFIDENCE"),
    ({"next_action": {}}, "QUALITY_INVALID_NEXT_ACTION"),
    ({"description": ""}, "QUALITY_INVALID_DESCRIPTION"),
    ({"rationale": " "}, "QUALITY_INVALID_RATIONALE"),
    ({"evidence_refs": None}, "QUALITY_INVALID_REFERENCES"),
    ({"evidence_refs": [{"source_id": "d", "source_version": 1, "location": None}]},
     "QUALITY_INVALID_REFERENCE"),
    ({"evidence_refs": [{"source_id": "d", "source_version": "0", "location": None}]},
     "QUALITY_UNPINNED_REFERENCE"),
    ({"evidence_refs": [{"source_id": "other", "source_version": "1", "location": None}]},
     "QUALITY_UNPINNED_REFERENCE"),
    ({"evidence_refs": [{"source_id": "d", "source_version": "1", "location": []}]},
     "QUALITY_INVALID_REFERENCE"),
    ({"extra": "PRIVATE_MODEL_TEXT"}, "QUALITY_INVALID_FIELDS"),
])
def test_strict_quality_validation_preserves_safe_metadata(patch, diagnostic):
    from app.quality.contract import QUALITY_SCHEMA

    task = TaskModel("QUALITY_REVIEW", "openai", "gpt-4.1-mini", "https://invalid",
                     "test", output_schema=QUALITY_SCHEMA)
    finding = {"description": "Risk", "rationale": "Unknown", "category": "RISK",
               "severity": "HIGH", "confidence": None, "next_action": None,
               "evidence_refs": []}
    adapter = FakeAdapter(json.dumps({"findings": [finding | patch]}))
    with pytest.raises(AIError) as exc:
        QualityAnalysisService(AIGateway(adapter), task).assess({}, "synthetic", {("d", "1")})
    assert exc.value.code == "AI_INVALID_PROVIDER_OUTPUT"
    assert exc.value.diagnostic == diagnostic
    assert exc.value.invocation["request_id"] == "req-1"
    assert exc.value.invocation["outcome"] == "failed"
    assert exc.value.invocation["configured_model"] == "gpt-4.1-mini"
    assert "PRIVATE_MODEL_TEXT" not in str(exc.value)
    assert adapter.calls == 1


@pytest.mark.parametrize("content,diagnostic", [
    ("not json", "QUALITY_INVALID_JSON"),
    ('{"findings": [], "extra": true}', "QUALITY_INVALID_ROOT"),
    ('{"findings": [null]}', "QUALITY_INVALID_FINDING"),
    ('{"findings": [{}]}', "QUALITY_INVALID_FIELDS"),
    (json.dumps({"findings": [{}] * 31}), "QUALITY_FINDING_LIMIT"),
])
def test_strict_quality_invalid_payload_is_diagnostic(content, diagnostic):
    from app.quality.contract import QUALITY_SCHEMA

    task = TaskModel("QUALITY_REVIEW", "openai", "gpt-4.1-mini", "https://invalid",
                     "test", output_schema=QUALITY_SCHEMA)
    adapter = FakeAdapter(content)
    with pytest.raises(AIError) as exc:
        QualityAnalysisService(AIGateway(adapter), task).assess({}, "synthetic", set())
    assert exc.value.diagnostic == diagnostic
    assert exc.value.invocation["request_id"] == "req-1"
    assert adapter.calls == 1
