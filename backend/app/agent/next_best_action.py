from dataclasses import dataclass

from app.agent.quality import GateProjection


@dataclass(frozen=True)
class NextAction:
    action: str
    rationale: str
    requires_analyst: bool


class NextBestActionSelector:
    """Apply deterministic eligibility before ranking any optional suggestions."""

    def select(
        self, pending_checkpoint: bool, gate: GateProjection | None
    ) -> NextAction:
        if pending_checkpoint:
            return NextAction(
                "ANSWER_ANALYST_CHECKPOINT",
                "A workflow decision is pending.",
                True,
            )
        if gate is not None and not gate.allowed:
            return NextAction("RESOLVE_QUALITY_BLOCKER", gate.reason, True)
        if gate is not None and gate.allowed:
            return NextAction(
                "CONTINUE_ANALYSIS",
                "Formal gate facts permit continuation.",
                False,
            )
        return NextAction(
            "PROVIDE_PROCESS_INFORMATION",
            "More process context is required.",
            True,
        )

    def select_v2(self, snapshot: dict, status: str) -> NextAction:
        """Project the current workflow without introducing new quality rules."""
        from app.agent.artifacts import confirmed_scope_facts

        if status == "COMPLETED":
            return NextAction("ANALYSIS_COMPLETED", "Analiza zakończona.", False)
        facts = confirmed_scope_facts(snapshot)
        if not {"trigger", "outcome", "roles", "scope"} <= facts.keys():
            return NextAction("CONFIRM_SCOPE", "Uzupełnij i potwierdź wymagany zakres.", True)
        if not snapshot.get("quality_assessment") or not snapshot.get("quality_gate"):
            return NextAction("REVIEW_QUALITY", "Potrzebna jest aktualna ocena jakości.", True)
        gate = snapshot["quality_gate"]
        if not gate["allowed"]:
            return NextAction("RESOLVE_QUALITY_BLOCKER", gate["reason"], True)
        return NextAction("COMPLETE_ANALYSIS", "Aktualna bramka pozwala zakończyć analizę.", True)
