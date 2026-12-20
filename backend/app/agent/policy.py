from dataclasses import dataclass


@dataclass(frozen=True)
class TransitionDecision:
    allowed: bool
    reason: str


class TransitionPolicy:
    """Deterministic transition authority; never infers approval from model output."""

    def evaluate(
        self, status: str, command: str, checkpoint_status: str | None = None
    ) -> TransitionDecision:
        if command == "submit_initial_input" and status == "AWAITING_ANALYST_INPUT":
            return TransitionDecision(True, "INITIAL_INPUT_ACCEPTED")
        if (
            command == "review_suggestions"
            and status == "AWAITING_SUGGESTION_REVIEW"
            and checkpoint_status == "PENDING"
        ):
            return TransitionDecision(True, "ANALYST_REVIEW_REQUIRED")
        return TransitionDecision(False, "ILLEGAL_TRANSITION")
