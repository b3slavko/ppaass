from dataclasses import dataclass, field
from typing import Literal

RuleStatus = Literal["PASS", "FAIL", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE"]
FindingCategory = Literal[
    "OMISSION", "AMBIGUITY", "INCONSISTENCY", "CONTRADICTION",
    "RISK", "CONTROL_WEAKNESS", "RESPONSIBILITY", "IMPROVEMENT", "OTHER",
]
Severity = Literal["INFO", "LOW", "MEDIUM", "HIGH", "BLOCKER"]


@dataclass(frozen=True)
class EvidenceRef:
    source_id: str
    source_version: str
    location: str | None = None


@dataclass(frozen=True)
class Finding:
    finding_id: str
    description: str
    category: FindingCategory
    severity: Severity
    rationale: str
    confidence: float | None
    evidence_refs: tuple[EvidenceRef, ...] = ()
    next_action: str | None = None
    origin: str = "LLM_CANDIDATE"
    verification_status: str = "UNVERIFIED_CANDIDATE"


@dataclass(frozen=True)
class Rule:
    rule_id: str
    description: str
    required_fact: str
    version: str = "1.0.0"


@dataclass(frozen=True)
class RuleOutcome:
    rule_id: str
    status: RuleStatus
    rationale: str


@dataclass(frozen=True)
class QualityAssessment:
    assessment_id: str
    rule_set_id: str
    rule_set_version: str
    rule_outcomes: tuple[RuleOutcome, ...]
    findings: tuple[Finding, ...]
    overall_status: str
    provider: str | None = None
    model: str | None = None
    prompt_version: str | None = None
    schema_version: str | None = None
    warnings: tuple[str, ...] = field(default_factory=tuple)
    invocation: dict | None = None
