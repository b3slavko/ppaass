import json
from dataclasses import asdict, dataclass
from typing import Protocol

from app.agent.context import TaskContext
from app.agent.quality import CandidateFinding, MandatoryRuleOutcome, QualityGateFacts
from app.ai.gateway import AIGateway, AIResult, TaskModel
from app.quality.service import QualityAnalysisService


@dataclass(frozen=True)
class CandidateSuggestions:
    suggestions: tuple[str, ...]
    provider: str = "deterministic-fake"
    model: str = "fixture-v1"
    prompt_version: str = "scope-discovery-v1"
    schema_version: str = "candidate-suggestions-v1"


class AgentTaskPort(Protocol):
    def suggest_next_questions(self, task_context: TaskContext) -> CandidateSuggestions: ...


class QualityAssessmentPort(Protocol):
    def assess(self, workflow_snapshot: dict) -> QualityGateFacts: ...


class FakeAgentTaskAdapter:
    """Offline deterministic adapter; suggestions remain untrusted until review."""

    def suggest_next_questions(self, task_context: TaskContext) -> CandidateSuggestions:
        del task_context
        return CandidateSuggestions(
            (
                "Which roles initiate and approve the process?",
                "What triggers the process and what outcome completes it?",
            )
        )


class FakeQualityGatewayAdapter:
    """Fixed offline fixture; never performs provider network I/O."""

    def complete(self, task, system, user):
        return AIResult(
            json.dumps({"findings": [{
                "description": "Verify the process approval responsibility.",
                "category": "RESPONSIBILITY",
                "severity": "BLOCKER",
                "rationale": "Synthetic candidate for analyst review.",
                "confidence": 0.5,
                "evidence_refs": [],
            }]}),
            task.provider, task.model, "quality-review-v1",
            "quality-findings-v1", None, 0, {},
        )


class QualityEngineAssessmentAdapter:
    """Connect deterministic quality review without external dispatch of unclassified text."""

    def assess(self, workflow_snapshot: dict) -> QualityGateFacts:
        confirmed = workflow_snapshot.get("confirmed_facts", [])
        context_text = "\n".join(
            item.get("text", "") for item in confirmed if isinstance(item, dict)
        )
        assessment = QualityAnalysisService(
            AIGateway(adapter=FakeQualityGatewayAdapter()),
            TaskModel("QUALITY_REVIEW", "fake", "fixture-v1", "", None),
        ).assess(
            {}, context_text or "No structured process facts.",
            {(ref["source_id"], ref["source_version"])
             for ref in workflow_snapshot.get("evidence_refs", [])},
        )
        outcomes = tuple(
            MandatoryRuleOutcome(item.rule_id, item.status)
            for item in assessment.rule_outcomes
        )
        candidates = tuple(
            CandidateFinding(item.finding_id, item.severity == "BLOCKER")
            for item in assessment.findings
        )
        return QualityGateFacts(
            outcomes, candidate_findings=candidates, assessment=asdict(assessment)
        )


class FailClosedQualityAssessmentAdapter(QualityEngineAssessmentAdapter):
    """Backward-compatible name for the connected deterministic quality adapter."""
