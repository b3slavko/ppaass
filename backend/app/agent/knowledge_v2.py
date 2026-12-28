"""Versioned, deterministic v2 working-knowledge policy. No I/O or model authority."""
import re
from dataclasses import asdict, dataclass, replace
from enum import StrEnum

from app.agent.knowledge_policy import (
    Action,
    Decision,
    Disposition,
    Profile,
    Result,
    Risk,
    Use,
    evaluate,
)

VERSION = "knowledge-risk-based-v2"
IDENTITY_VERSION = "pl-typed-v1"


class Relation(StrEnum):
    EQUIVALENT = "EQUIVALENT"
    CONFLICT = "CONFLICT"
    INDEPENDENT = "INDEPENDENT"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class Assertion:
    scope: str
    subject: str
    relation: str
    value: str
    qualifier: str
    modality: str
    category: str
    topic: str


@dataclass(frozen=True)
class Span:
    offset: int
    text: str
    assertion: Assertion


# Closed vocabulary: never accept arbitrary trailing text as a safe value.
# Explicit qualifiers are not normalized away, even if a model proposes a match.
_RULES = (
    (r"(konsultant|pracownik|operator) rejestruje zgłoszenie w (crm|erp)",
     "zgłoszenie", "registration", "Rejestracja zgłoszenia", 2, 1),
    (r"zgłoszenie jest rejestrowane w (crm|erp)",
     "zgłoszenie", "registration", "Rejestracja zgłoszenia", 1, 0),
    (r"zgłoszenie otrzymuje (identyfikator|numer)",
     "zgłoszenie", "identifier", "Identyfikator zgłoszenia", 1, 0),
    (r"kanał zgłoszenia to (e-mail|poczta elektroniczna|telefon|formularz)",
     "zgłoszenie", "channel", "Kanał zgłoszenia", 1, 0),
    (r"(pracownik|konsultant) przyjmuje reklamację w (systemie obsługi|crm|erp)",
     "reklamacja", "intake", "Przyjęcie reklamacji", 2, 1),
    (r"wejście zgłoszenia to (formularz|wiadomość e-mail)",
     "zgłoszenie", "input", "Wejście zgłoszenia", 1, 0),
    (r"wyjście rejestracji to (numer zgłoszenia|potwierdzenie rejestracji)",
     "zgłoszenie", "output", "Wyjście rejestracji", 1, 0),
    (r"narzędzie ewidencji to (crm|erp)",
     "ewidencja", "tool", "Narzędzie ewidencji", 1, 0),
)


def parse_assertion(text: str) -> Assertion | None:
    if not isinstance(text, str) or not text.strip() or "\n" in text.strip():
        return None
    value = text.strip().casefold().removesuffix(".")
    scope = "analysis"
    variant = re.fullmatch(r"w wariancie ([a-z]): (.+)", value)
    if variant:
        scope, value = "variant:" + variant[1], variant[2]
    for pattern, subject, relation, topic, v, q in _RULES:
        match = re.fullmatch(pattern, value)
        if match:
            normalized = match[v]
            if relation == "channel" and normalized == "poczta elektroniczna":
                normalized = "e-mail"
            # Identifier and number are not assumed equivalent without a defined mapping.
            return Assertion(scope, subject, relation, normalized,
                             match[q] if q else "", "DECLARED", "FACT",
                             topic if scope == "analysis" else f"{topic} · {scope}")
    if field := re.fullmatch(r"pole ([1-9][0-9]{0,2}) wymaga uzupełnienia", value):
        return Assertion(scope, "pole:"+field[1], "missing", "", "", "UNKNOWN",
                         "CONSTRAINT", f"Pole {field[1]} · {scope}")
    if value == "nie ustalono identyfikatora zgłoszenia":
        return Assertion(scope, "zgłoszenie", "identifier", "", "", "UNKNOWN",
                         "QUESTION", "Identyfikator zgłoszenia" if scope == "analysis"
                         else f"Identyfikator zgłoszenia · {scope}")
    if value == "przyczyna opóźnień może wynikać z obciążenia zespołu":
        return Assertion(scope, "opóźnienia", "cause", "obciążenie zespołu", "",
                         "HYPOTHESIS", "PROBLEM", "Hipoteza przyczyny opóźnień"
                         if scope == "analysis" else f"Hipoteza przyczyny opóźnień · {scope}")
    return None


def boundary_identity(text: str) -> Assertion | None:
    """Recognize a small set of reserved clauses for overlap checks, never admission."""
    if not isinstance(text, str):
        return None
    value = text.strip().casefold().removesuffix(".")
    sla = re.fullmatch(r"sla wynosi ([1-9][0-9]{0,2}) dni(?: robocze| roboczych)?", value)
    if sla:
        return Assertion("analysis", "zgłoszenie", "sla", sla[1], value, "DECLARED",
                         "RULE", "SLA")
    deadline = re.fullmatch(r"analityk przyjmuje termin analizy ([1-9][0-9]{0,2}) tygodnie",
                            value)
    if deadline:
        return Assertion("analysis", "analiza", "deadline", deadline[1], value,
                         "DECISION", "DECISION", "Termin")
    return None


def identity_for_review(text: str) -> Assertion | None:
    return parse_assertion(text) or boundary_identity(text)


def compare_identity(a: Assertion | None, b: Assertion | None) -> Relation:
    if a is None or b is None:
        return Relation.UNKNOWN
    if a.scope != b.scope:
        return (Relation.INDEPENDENT if a.scope.startswith("variant:")
                and b.scope.startswith("variant:") else Relation.UNKNOWN)
    # Explicitly typed disjoint relation slots, not free-text topic similarity.
    if (a.subject, a.relation) != (b.subject, b.relation):
        if a.subject == b.subject and {a.relation, b.relation} in (
            {"channel", "input"}, {"identifier", "output"},
        ):
            return Relation.UNKNOWN
        return Relation.INDEPENDENT
    if a.qualifier != b.qualifier:
        return Relation.UNKNOWN
    if (a.value, a.modality, a.category) == (b.value, b.modality, b.category):
        return Relation.EQUIVALENT
    return Relation.CONFLICT


def source_spans(text: str) -> list[Span]:
    """Accept only complete independently typed lines; ambiguous context defers all."""
    spans, offset = [], 0
    for line in text.splitlines(keepends=True):
        value = line.strip()
        if value:
            assertion = identity_for_review(value)
            if assertion is None or any(
                compare_identity(assertion, span.assertion) != Relation.INDEPENDENT
                for span in spans
            ):
                return []
            spans.append(Span(offset + len(line) - len(line.lstrip()), value, assertion))
        offset += len(line)
    return spans


def evaluate_v2(ctx, op, *, profile=Profile.RISK_BASED) -> Result:
    """Reuse the v1 security/authority envelope; override only known admission decisions."""
    base = evaluate(ctx, op, profile=profile)
    result = replace(base, policy_version=VERSION)
    if op.action not in (Action.ADMIT, Action.ATTACH_EVIDENCE):
        return result
    if base.reason not in (
        "ROUTINE_SOURCE_ALIGNED", "NOT_ROUTINE_DECLARATION", "OUTSIDE_ROUTINE_ALLOWLIST",
        "EXACT_DUPLICATE", "EQUIVALENCE_NOT_ESTABLISHED",
    ):
        return result
    typed = parse_assertion(op.claim.text)
    if (typed is None or op.claim.area != "PROCESS"
            or (typed.modality, typed.category) != (op.claim.modality, op.claim.category)):
        return Result(Decision.DEFER, "TYPED_SOURCE_REQUIRED", policy_version=VERSION)
    if op.action == Action.ATTACH_EVIDENCE:
        prior = op.prior
        if (prior is None or prior.disposition not in (
                Disposition.OPERATIONAL, Disposition.HUMAN_CONFIRMED)
                or prior.claim.category != typed.category
                or prior.claim.modality != typed.modality
                or compare_identity(typed, parse_assertion(prior.claim.text))
                != Relation.EQUIVALENT):
            return Result(Decision.DEFER, "TYPED_EQUIVALENCE_REQUIRED", policy_version=VERSION)
        return Result(Decision.ALLOW_NONDESTRUCTIVE, "TYPED_EQUIVALENT",
                      policy_version=VERSION)
    uses = (Use.WORKING_CONTEXT,)
    if typed.modality == "DECLARED":
        uses += (Use.DRAFT_ARTIFACT,)
    return Result(Decision.ALLOW_OPERATIONAL, "TYPED_SOURCE_ALIGNED", Risk.LOW,
                  Disposition.OPERATIONAL, uses, policy_version=VERSION)


def admit_metadata(ctx, op, operation_id: str) -> dict:
    result = evaluate_v2(ctx, op)
    if (result.decision != Decision.ALLOW_OPERATIONAL or not isinstance(operation_id, str)
            or not operation_id.strip() or len(operation_id) > 128 or "\x00" in operation_id):
        raise ValueError("Operational admission is not permitted.")
    typed = parse_assertion(op.claim.text)
    e = op.evidence
    return {
        "schema_version": 2, "policy_version": VERSION, "profile": result.profile.value,
        "operation_id": operation_id, "project_id": ctx.project_id, "analysis_id": ctx.analysis_id,
        "input_state_version": ctx.state_version, "actor_type": "POLICY",
        "decision": result.decision.value, "reason_codes": [result.reason],
        "disposition": result.disposition.value, "epistemic_state": typed.modality,
        "evidence_state": "SUPPORTS" if typed.modality == "DECLARED" else "LINKED",
        "risk": "LOW", "freshness": "CURRENT", "allowed_uses": [use.value for use in result.uses],
        "identity_version": IDENTITY_VERSION, "identity": asdict(typed),
        "source_ref": {"source_id": e.source_id, "version": e.version, "locator": e.locator,
                       "origin": e.origin, "checksum": e.checksum or None},
    }


def read_v2_dimensions(event: dict) -> dict:
    """Reject inconsistent v2 metadata; never infer authority from a model label."""
    m = event["knowledge_policy"]
    typed = parse_assertion(event.get("text"))
    if typed is None:
        raise ValueError("Unknown typed assertion.")
    status = "OPEN" if typed.modality == "UNKNOWN" else typed.modality
    uses = ["WORKING_CONTEXT", "DRAFT_ARTIFACT"] if status == "DECLARED" else ["WORKING_CONTEXT"]
    expected = {
        "schema_version": 2, "policy_version": VERSION, "profile": "risk_based",
        "actor_type": "POLICY", "decision": "ALLOW_OPERATIONAL",
        "reason_codes": ["TYPED_SOURCE_ALIGNED"], "disposition": "OPERATIONAL",
        "epistemic_state": typed.modality,
        "evidence_state": "SUPPORTS" if status == "DECLARED" else "LINKED",
        "risk": "LOW", "freshness": "CURRENT", "allowed_uses": uses,
        "identity_version": IDENTITY_VERSION, "identity": asdict(typed),
    }
    if (type(m.get("schema_version")) is not int
            or any(m.get(k) != v for k, v in expected.items())
            or event.get("status") != status or event.get("category") != typed.category
            or event.get("area") != "PROCESS"
            or type(m.get("input_state_version")) is not int or m["input_state_version"] < 1
            or not all(isinstance(m.get(k), str) and m[k].strip() and "\x00" not in m[k]
                       for k in ("project_id", "analysis_id", "operation_id"))):
        raise ValueError("Inconsistent v2 policy record.")
    source = m.get("source_ref")
    if (not isinstance(source, dict)
            or not all(isinstance(source.get(k), str) and source[k].strip()
                       and "\x00" not in source[k] for k in ("source_id", "version", "locator"))
            or source.get("origin") not in ("ANALYST", "DOCUMENT")
            or (source["origin"] == "DOCUMENT" and (
                not isinstance(source.get("checksum"), str)
                or not re.fullmatch(r"[a-fA-F0-9]{64}", source["checksum"])
            ))):
        raise ValueError("Invalid v2 evidence reference.")
    return {key: m[key] for key in ("epistemic_state", "evidence_state",
                                   "disposition", "risk", "freshness")} | {"legacy_status": status}
