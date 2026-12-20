from dataclasses import dataclass
from typing import Protocol

from app.agent.context import TaskContext
from app.agent.quality import MandatoryRuleOutcome, QualityGateFacts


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


class FailClosedQualityAssessmentAdapter:
    """Until Issue #62 is integrated, quality assessment cannot produce a pass."""

    def assess(self, workflow_snapshot: dict) -> QualityGateFacts:
        del workflow_snapshot
        return QualityGateFacts(
            (MandatoryRuleOutcome("QUALITY_ENGINE_NOT_CONNECTED", "INSUFFICIENT_EVIDENCE"),)
        )
