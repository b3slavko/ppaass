from dataclasses import dataclass
from app.agent.quality import GateProjection

@dataclass(frozen=True)
class NextAction:
    action: str
    rationale: str
    requires_analyst: bool

class NextBestActionSelector:
    """Deterministic eligibility first; it never creates authority or bypasses a gate."""
    def select(self, pending_checkpoint: bool, gate: GateProjection | None) -> NextAction:
        if pending_checkpoint:
            return NextAction("ANSWER_ANALYST_CHECKPOINT", "A workflow decision is pending.", True)
        if gate is not None and not gate.allowed:
            return NextAction("RESOLVE_QUALITY_BLOCKER", gate.reason, True)
        if gate is not None and gate.allowed:
            return NextAction("CONTINUE_ANALYSIS", "Formal gate facts permit continuation.", False)
        return NextAction("PROVIDE_PROCESS_INFORMATION", "More process context is required.", True)
