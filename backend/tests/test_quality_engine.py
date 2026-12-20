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
