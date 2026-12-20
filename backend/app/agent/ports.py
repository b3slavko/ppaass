from dataclasses import dataclass
from typing import Protocol

from app.agent.context import TaskContext
from app.agent.quality import CandidateFinding, MandatoryRuleOutcome, QualityGateFacts
from app.ai.gateway import AIGateway, TaskModel
from app.config import settings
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


class QualityEngineAssessmentAdapter:
    """Connects workflow quality review to the deterministic Quality Engine path.

    Workflow text is not automatically classified as synthetic, so this adapter
    deliberately does not dispatch it to an external provider.
    """

    def assess(self, workflow_snapshot: dict) -> QualityGateFacts:
        confirmed = workflow_snapshot.get("confirmed_facts", [])
        context_text = "\n".join(
            item.get("text", "") for item in confirmed if isinstance(item, dict)
        )
        assessment = QualityAnalysisService().assess({}, context_text or "No structured process facts.", set())
        outcomes = tuple(
            MandatoryRuleOutcome(item.rule_id, item.status)
            for item in assessment.rule_outcomes
        )
        candidates = tuple(
            CandidateFinding(item.finding_id, item.severity == "BLOCKER")
            for item in assessment.findings
        )
        return QualityGateFacts(outcomes, candidate_findings=candidates)


class FailClosedQualityAssessmentAdapter(QualityEngineAssessmentAdapter):
    """Backward-compatible name for the connected deterministic quality adapter."""
