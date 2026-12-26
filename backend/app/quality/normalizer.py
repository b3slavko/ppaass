"""Strict normalization of untrusted LLM candidate findings."""
from uuid import uuid4

from app.quality.contract import CATEGORIES, EVIDENCE_SCHEMA, FINDING_SCHEMA, SEVERITIES
from app.quality.models import EvidenceRef, Finding


class FindingValidationError(ValueError):
    """Fixed diagnostic codes only; never interpolate untrusted provider content."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def check(condition, code):
    if not condition:
        raise FindingValidationError(code)


def safe_text(value):
    if not isinstance(value, str) or "\x00" in value:
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


class FindingNormalizer:
    def normalize(
        self, raw: object, allowed_evidence: set[tuple[str, str]], *, strict: bool = False,
    ) -> tuple[Finding, ...]:
        check(isinstance(raw, dict) and isinstance(raw.get("findings"), list),
              "QUALITY_INVALID_ROOT")
        if strict:
            check(set(raw) == {"findings"}, "QUALITY_INVALID_ROOT")
        check(len(raw["findings"]) <= 30, "QUALITY_FINDING_LIMIT")
        findings = []
        for item in raw["findings"]:
            check(isinstance(item, dict), "QUALITY_INVALID_FINDING")
            if strict:
                check(set(item) == set(FINDING_SCHEMA["required"]), "QUALITY_INVALID_FIELDS")
            description, rationale = item.get("description"), item.get("rationale")
            category = item.get("category", "OTHER")
            severity = item.get("severity", "MEDIUM")
            if not strict:
                category, severity = str(category).upper(), str(severity).upper()
            check(safe_text(description) and 1 <= len(description.strip()) <= 2000
                  and len(description) <= 2000, "QUALITY_INVALID_DESCRIPTION")
            check(safe_text(rationale) and 1 <= len(rationale.strip()) <= 3000
                  and len(rationale) <= 3000, "QUALITY_INVALID_RATIONALE")
            check(isinstance(category, str) and category in CATEGORIES,
                  "QUALITY_INVALID_CATEGORY")
            check(isinstance(severity, str) and severity in SEVERITIES,
                  "QUALITY_INVALID_SEVERITY")
            confidence = item.get("confidence")
            check(confidence is None or (
                type(confidence) in (int, float) and 0 <= confidence <= 1
            ), "QUALITY_INVALID_CONFIDENCE")
            next_action = item.get("next_action")
            check(next_action is None or safe_text(next_action),
                  "QUALITY_INVALID_NEXT_ACTION")
            raw_refs = item.get("evidence_refs", [])
            check(isinstance(raw_refs, list), "QUALITY_INVALID_REFERENCES")
            refs = []
            for ref in raw_refs:
                check(isinstance(ref, dict), "QUALITY_INVALID_REFERENCE")
                if strict:
                    check(set(ref) == set(EVIDENCE_SCHEMA["required"]),
                          "QUALITY_INVALID_REFERENCE")
                source_id, version = ref.get("source_id"), ref.get("source_version")
                check(safe_text(source_id) and bool(source_id)
                      and safe_text(version) and bool(version),
                      "QUALITY_INVALID_REFERENCE")
                location = ref.get("location")
                check(location is None or safe_text(location),
                      "QUALITY_INVALID_REFERENCE")
                check((source_id, version) in allowed_evidence, "QUALITY_UNPINNED_REFERENCE")
                refs.append(EvidenceRef(source_id, version, location))
            findings.append(Finding(
                finding_id=str(uuid4()), description=description.strip(),
                category=category, severity=severity, rationale=rationale.strip(),
                confidence=confidence, evidence_refs=tuple(refs), next_action=next_action,
            ))
        return tuple(findings)
