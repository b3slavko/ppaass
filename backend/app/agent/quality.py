from dataclasses import dataclass

from app.agent.errors import WorkflowPolicyError


@dataclass(frozen=True)
class MandatoryRuleOutcome:
    rule_id: str
    status: str


@dataclass(frozen=True)
class CandidateFinding:
    finding_id: str
    potential_blocker: bool


@dataclass(frozen=True)
class QualityGateFacts:
    mandatory_outcomes: tuple[MandatoryRuleOutcome, ...]
    analyst_confirmed_blockers: frozenset[str] = frozenset()
    candidate_findings: tuple[CandidateFinding, ...] = ()
    assessment: dict | None = None


@dataclass(frozen=True)
class GateProjection:
    allowed: bool
    reason: str
    blocking_rule_ids: tuple[str, ...]
    blocking_finding_ids: tuple[str, ...]


class QualityGateCoordinator:
    """Project formal rules and analyst dispositions without trusting LLM candidates."""

    def project(self, facts: QualityGateFacts) -> GateProjection:
        valid = {"PASS", "FAIL", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE"}
        if any(item.status not in valid for item in facts.mandatory_outcomes):
            raise WorkflowPolicyError("Unknown mandatory rule outcome.")
        if not facts.mandatory_outcomes:
            return GateProjection(False, "INSUFFICIENT_EVIDENCE", (), ())

        failed = tuple(
            item.rule_id for item in facts.mandatory_outcomes if item.status == "FAIL"
        )
        insufficient = tuple(
            item.rule_id
            for item in facts.mandatory_outcomes
            if item.status == "INSUFFICIENT_EVIDENCE"
        )
        confirmed = tuple(sorted(facts.analyst_confirmed_blockers))
        if failed:
            return GateProjection(False, "MANDATORY_RULE_FAILED", failed, confirmed)
        if insufficient:
            return GateProjection(False, "INSUFFICIENT_EVIDENCE", insufficient, confirmed)
        if confirmed:
            return GateProjection(False, "ANALYST_CONFIRMED_BLOCKER", (), confirmed)
        return GateProjection(True, "NO_FORMAL_BLOCKERS", (), ())
