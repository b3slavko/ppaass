from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class CandidateSuggestions:
    suggestions: tuple[str, ...]
    provider: str = "deterministic-fake"
    model: str = "fixture-v1"
    prompt_version: str = "scope-discovery-v1"
    schema_version: str = "candidate-suggestions-v1"


class AgentTaskPort(Protocol):
    def suggest_next_questions(self, analyst_input: str) -> CandidateSuggestions: ...


class FakeAgentTaskAdapter:
    """Offline deterministic adapter; suggestions remain untrusted until review."""

    def suggest_next_questions(self, analyst_input: str) -> CandidateSuggestions:
        del analyst_input
        return CandidateSuggestions(
            (
                "Which roles initiate and approve the process?",
                "What triggers the process and what outcome completes it?",
            )
        )
