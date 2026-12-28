"""Pure, versioned admission policy for the trial register.

Only trusted application code constructs Context/Evidence from scoped persistence
and source resolution. Model fields are candidates, never permission or evidence.
This module returns a plan; it does not persist, call AI, or satisfy quality gates.
"""
import re
from dataclasses import dataclass
from enum import StrEnum

POLICY_VERSION = "knowledge-risk-based-v1"


class Profile(StrEnum):
    RISK_BASED = "risk_based"
    FULL_AUTONOMY = "full_autonomy"


class Action(StrEnum):
    ADMIT = "ADMIT"
    ATTACH_EVIDENCE = "ATTACH_EVIDENCE"
    GROUP = "GROUP"
    DEFER = "DEFER"
    INVALIDATE = "INVALIDATE"
    REPLACE = "REPLACE"
    RESOLVE_CONFLICT = "RESOLVE_CONFLICT"
    HUMAN_CONFIRM = "HUMAN_CONFIRM"
    UNDO = "UNDO"
    GATE_OVERRIDE = "GATE_OVERRIDE"
    DELETE_HISTORY = "DELETE_HISTORY"
    CHANGE_PROFILE = "CHANGE_PROFILE"


class Decision(StrEnum):
    ALLOW_OPERATIONAL = "ALLOW_OPERATIONAL"
    ALLOW_NONDESTRUCTIVE = "ALLOW_NONDESTRUCTIVE"
    DEFER = "DEFER"
    REQUIRE_HUMAN = "REQUIRE_HUMAN"
    DENY = "DENY"


class Risk(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    UNKNOWN = "UNKNOWN"


class Disposition(StrEnum):
    CANDIDATE = "CANDIDATE"
    OPERATIONAL = "OPERATIONAL"
    HUMAN_CONFIRMED = "HUMAN_CONFIRMED"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"


class Use(StrEnum):
    WORKING_CONTEXT = "WORKING_CONTEXT"
    DRAFT_ARTIFACT = "DRAFT_ARTIFACT"
    VERIFIED_OUTPUT = "VERIFIED_OUTPUT"
    FORMAL_GATE = "FORMAL_GATE"


@dataclass(frozen=True)
class Context:
    project_id: str
    analysis_id: str
    state_version: int
    expected_version: int
    authorized: bool
    completed: bool


@dataclass(frozen=True)
class Evidence:
    project_id: str
    analysis_id: str
    source_id: str
    version: str
    locator: str
    text: str
    origin: str
    resolved: bool
    stale: bool = False
    checksum: str = ""


@dataclass(frozen=True)
class Claim:
    area: str
    topic: str
    text: str
    category: str
    modality: str
    model_risk: Risk | None = None
    conflict: bool = False
    rejected_before: bool = False
    target_id: int = 0
    material: bool = False


@dataclass(frozen=True)
class Admission:
    claim: Claim
    entry_id: int
    revision: int
    disposition: Disposition
    project_id: str
    analysis_id: str


@dataclass(frozen=True)
class Operation:
    action: Action
    claim: Claim
    evidence: Evidence
    prior: Admission | None = None
    expected_revision: int = 0


@dataclass(frozen=True)
class Result:
    decision: Decision
    reason: str
    risk: Risk = Risk.UNKNOWN
    disposition: Disposition = Disposition.CANDIDATE
    uses: tuple[Use, ...] = ()
    actor: str = "POLICY"
    profile: Profile = Profile.RISK_BASED
    policy_version: str = POLICY_VERSION


def _positive(value: object) -> bool:
    return type(value) is int and value > 0


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\x00" not in value


# Narrow deterministic allowlist for the synthetic prototype, not a general
# natural-language risk classifier. Full statement equality prevents extracting
# a positive clause from a question, quotation, negation or mixed instruction.
_SLOTS = (
    (r"(?:(?:Konsultant|Pracownik|Operator) rejestruje zgłoszenie w (?:CRM|ERP)"
     r"|Zgłoszenie jest rejestrowane w (?:CRM|ERP))\.?", "Rejestracja zgłoszenia"),
    (r"Zgłoszenie otrzymuje (?:identyfikator|numer)\.?", "Identyfikator zgłoszenia"),
    (r"Kanał zgłoszenia to (?:e-mail|telefon|formularz)\.?", "Kanał zgłoszenia"),
)


def routine_slot(text: str) -> str | None:
    for pattern, topic in _SLOTS:
        if re.fullmatch(pattern, text.strip(), re.IGNORECASE):
            return topic
    return None

def _same_claim(a: Claim, b: Claim) -> bool:
    return (a.area, a.topic, a.text, a.category, a.modality) == (
        b.area, b.topic, b.text, b.category, b.modality
    )


def evaluate(
    ctx: Context, op: Operation, *, profile: Profile = Profile.RISK_BASED,
) -> Result:
    """Fail closed on unknown profile, operation, scope, revision or authority."""
    def deny(reason: str) -> Result:
        return Result(Decision.DENY, reason)

    if profile != Profile.RISK_BASED:
        return deny("PROFILE_UNAVAILABLE")
    if (ctx.authorized is not True or ctx.completed is not False
            or not _text(ctx.project_id) or not _text(ctx.analysis_id)
            or not _positive(ctx.state_version) or not _positive(ctx.expected_version)
            or ctx.state_version != ctx.expected_version):
        return deny("CONTEXT_INVALID")
    if not isinstance(op.action, Action):
        return deny("UNKNOWN_OPERATION")
    c, e = op.claim, op.evidence
    if e.project_id != ctx.project_id or e.analysis_id != ctx.analysis_id:
        return deny("SOURCE_SCOPE_MISMATCH")
    if (not all(_text(v) for v in (c.topic, c.text, e.source_id, e.version, e.locator))
            or c.area not in ("ANALYSIS", "PROCESS")
            or c.topic.casefold() == "analyst_memory"
            or c.category not in ("FACT", "RULE", "NEED", "PROBLEM", "CONSTRAINT",
                                  "DECISION", "QUESTION")
            or c.modality not in ("DECLARED", "ASSUMED", "HYPOTHESIS", "VERIFIED", "UNKNOWN")
            or type(c.target_id) is not int or c.target_id < 0
            or type(op.expected_revision) is not int or op.expected_revision < 0
            or any(type(v) is not bool for v in (c.conflict, c.rejected_before, c.material))):
        return deny("INVALID_INPUT")
    if op.prior is not None:
        if (op.prior.project_id != ctx.project_id or op.prior.analysis_id != ctx.analysis_id
                or not _positive(op.prior.entry_id) or not _positive(op.prior.revision)
                or op.expected_revision != op.prior.revision
                or c.target_id not in (0, op.prior.entry_id)
                or op.prior.claim.area != c.area):
            return deny("TARGET_REVISION_MISMATCH")
    elif op.expected_revision != 0:
        return deny("MISSING_TARGET")

    if op.action in (Action.GATE_OVERRIDE, Action.DELETE_HISTORY, Action.CHANGE_PROFILE):
        return deny("RESERVED_OPERATION")
    if op.action in (Action.REPLACE, Action.RESOLVE_CONFLICT, Action.HUMAN_CONFIRM, Action.UNDO):
        return Result(Decision.REQUIRE_HUMAN, "EXPLICIT_HUMAN_COMMAND_REQUIRED")
    if op.action in (Action.GROUP, Action.DEFER, Action.INVALIDATE):
        # A non-destructive plan only. The caller must enforce exact affected refs.
        return Result(Decision.ALLOW_NONDESTRUCTIVE, "NO_AUTHORITY_CHANGE")

    if (e.resolved is not True or e.stale is not False
            or e.origin not in ("ANALYST", "DOCUMENT") or not _text(e.text)
            or (e.origin == "DOCUMENT" and not re.fullmatch(r"[a-fA-F0-9]{64}", e.checksum))
            or c.text.strip() != e.text.strip()):
        return Result(Decision.DEFER, "EVIDENCE_NOT_ALIGNED")
    if c.conflict or c.rejected_before or c.material:
        return Result(Decision.REQUIRE_HUMAN, "MATERIAL_OR_CONFLICT", Risk.HIGH)
    if c.model_risk not in (None, Risk.LOW):
        risk = c.model_risk if isinstance(c.model_risk, Risk) else Risk.UNKNOWN
        return Result(Decision.DEFER, "RISK_ESCALATION", risk)

    if op.action == Action.ATTACH_EVIDENCE:
        if (op.prior is None or op.prior.disposition not in (
                Disposition.OPERATIONAL, Disposition.HUMAN_CONFIRMED)
                or not _same_claim(c, op.prior.claim)):
            return Result(Decision.DEFER, "EQUIVALENCE_NOT_ESTABLISHED")
        return Result(Decision.ALLOW_NONDESTRUCTIVE, "EXACT_DUPLICATE")
    if op.action != Action.ADMIT:
        return deny("UNKNOWN_OPERATION")
    if op.prior is not None or c.target_id:
        return Result(Decision.REQUIRE_HUMAN, "EXISTING_ENTRY")
    if c.category == "DECISION":
        return Result(Decision.REQUIRE_HUMAN, "RESERVED_DECISION", Risk.HIGH)
    if c.category != "FACT" or c.modality != "DECLARED" or c.area != "PROCESS":
        return Result(Decision.DEFER, "NOT_ROUTINE_DECLARATION")
    if routine_slot(c.text) is None:
        return Result(Decision.DEFER, "OUTSIDE_ROUTINE_ALLOWLIST")
    return Result(
        Decision.ALLOW_OPERATIONAL, "ROUTINE_SOURCE_ALIGNED", Risk.LOW,
        Disposition.OPERATIONAL, (Use.WORKING_CONTEXT, Use.DRAFT_ARTIFACT),
    )


def legacy_dimensions(event: dict) -> dict:
    """Read-only compatibility projection; never infer verification or admission."""
    status = event.get("status")
    return {
        "epistemic_state": {
            "DECLARED": "DECLARED", "HYPOTHESIS": "HYPOTHESIS",
        }.get(status, "UNKNOWN"),
        "evidence_state": "NONE",
        "disposition": "SUPERSEDED" if status == "WITHDRAWN" else "CANDIDATE",
        "legacy_status": status,
        "risk": "UNKNOWN",
        "freshness": "UNKNOWN",
    }


def admission_metadata(ctx: Context, op: Operation, operation_id: str) -> dict:
    """Construct JSON-compatible metadata for an allowed new operational entry.

    Re-evaluate, rather than accepting a caller-supplied result. The application
    must persist this with the existing snapshot/event and operation record in
    one transaction, after checking the latest version. No text is duplicated.
    """
    result = evaluate(ctx, op)
    if result.decision != Decision.ALLOW_OPERATIONAL or not _text(operation_id):
        raise ValueError("Operational admission is not permitted.")
    if len(operation_id) > 128:
        raise ValueError("Invalid operation ID.")
    e = op.evidence
    return {
        "schema_version": 1,
        "policy_version": result.policy_version,
        "profile": result.profile.value,
        "operation_id": operation_id,
        "project_id": ctx.project_id,
        "analysis_id": ctx.analysis_id,
        "input_state_version": ctx.state_version,
        "actor_type": result.actor,
        "decision": result.decision.value,
        "reason_codes": [result.reason],
        "disposition": result.disposition.value,
        "epistemic_state": "DECLARED",
        "evidence_state": "SUPPORTS",
        "risk": result.risk.value,
        "freshness": "CURRENT",
        "allowed_uses": [use.value for use in result.uses],
        "source_ref": {
            "source_id": e.source_id, "version": e.version, "locator": e.locator,
            "origin": e.origin, "checksum": e.checksum or None,
        },
    }


def read_dimensions(event: dict) -> dict:
    """Read policy metadata without mutating legacy records or granting gate use.

    A future policy schema must be explicitly supported; unknown schemas are
    never interpreted as an authorization. Legacy status remains available.
    """
    if "knowledge_policy" not in event:
        if "human_confirmation" not in event:
            return legacy_dimensions(event)
        human = event["human_confirmation"]
        if (not isinstance(human, dict) or event.get("status") != "CONFIRMED"
                or human.get("actor_type") != "HUMAN"
                or human.get("policy_version") not in (POLICY_VERSION, "knowledge-risk-based-v2")
                or human.get("epistemic_state") != "DECLARED"
                or not _positive(human.get("entry_id"))
                or not _positive(human.get("confirmed_version"))
                or human["entry_id"] != event.get("entry_id")
                or not all(_text(human.get(k)) for k in ("actor_ref", "turn_id"))
                or not isinstance(human.get("source_ref"), dict)):
            raise ValueError("Invalid human confirmation metadata.")
        if human["policy_version"] == "knowledge-risk-based-v2":
            from app.agent.knowledge_v2 import parse_assertion

            typed = parse_assertion(event.get("text"))
            if typed is None or typed.modality != "DECLARED" or typed.category != "FACT":
                raise ValueError("Invalid v2 human confirmation.")
        return {
            "epistemic_state": "DECLARED", "evidence_state": "SUPPORTS",
            "disposition": "HUMAN_CONFIRMED", "risk": "LOW",
            "freshness": "UNKNOWN", "legacy_status": event["status"],
        }
    metadata = event["knowledge_policy"]
    if isinstance(metadata, dict) and metadata.get("schema_version") == 2:
        from app.agent.knowledge_v2 import read_v2_dimensions

        return read_v2_dimensions(event)
    if (not isinstance(metadata, dict) or type(metadata.get("schema_version")) is not int
            or metadata["schema_version"] != 1
            or metadata.get("policy_version") != POLICY_VERSION
            or metadata.get("profile") != Profile.RISK_BASED
            or metadata.get("decision") != Decision.ALLOW_OPERATIONAL
            or metadata.get("disposition") != Disposition.OPERATIONAL
            or metadata.get("actor_type") != "POLICY"
            or metadata.get("epistemic_state") != "DECLARED"
            or metadata.get("evidence_state") != "SUPPORTS"
            or metadata.get("risk") != Risk.LOW
            or metadata.get("freshness") != "CURRENT"
            or metadata.get("reason_codes") != ["ROUTINE_SOURCE_ALIGNED"]
            or not _positive(metadata.get("input_state_version"))
            or not all(_text(metadata.get(k)) for k in (
                "operation_id", "project_id", "analysis_id",
            ))
            or metadata.get("allowed_uses") != [Use.WORKING_CONTEXT, Use.DRAFT_ARTIFACT]
            or event.get("status") != "DECLARED"):
        raise ValueError("Unsupported or inconsistent knowledge policy record.")
    source = metadata.get("source_ref")
    if (not isinstance(source, dict)
            or not all(_text(source.get(k)) for k in ("source_id", "version", "locator"))
            or source.get("origin") not in ("ANALYST", "DOCUMENT")
            or (source.get("origin") == "DOCUMENT" and (
                not isinstance(source.get("checksum"), str)
                or not re.fullmatch(r"[a-fA-F0-9]{64}", source["checksum"])
            ))):
        raise ValueError("Invalid knowledge source metadata.")
    return {
        "epistemic_state": "DECLARED",
        "evidence_state": "SUPPORTS",
        "disposition": "OPERATIONAL",
        "risk": "LOW",
        "freshness": metadata.get("freshness", "UNKNOWN"),
        "legacy_status": event["status"],
    }
