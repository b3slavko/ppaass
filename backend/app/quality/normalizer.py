"""Strict normalization of untrusted LLM candidate findings."""
from uuid import uuid4

from app.quality.models import EvidenceRef, Finding

CATEGORIES = {
    "OMISSION", "AMBIGUITY", "INCONSISTENCY", "CONTRADICTION",
    "RISK", "CONTROL_WEAKNESS", "RESPONSIBILITY", "IMPROVEMENT", "OTHER",
}
SEVERITIES = {"INFO", "LOW", "MEDIUM", "HIGH", "BLOCKER"}


class FindingNormalizer:
    def normalize(
        self, raw: object, allowed_evidence: set[tuple[str, str]]
    ) -> tuple[Finding, ...]:
        if not isinstance(raw, dict) or not isinstance(raw.get("findings"), list):
            raise ValueError("Expected an object with a findings array.")
        if len(raw["findings"]) > 30:
            raise ValueError("Finding count exceeds the prototype limit.")
        findings = []
        for item in raw["findings"]:
            if not isinstance(item, dict):
                raise ValueError("Finding must be an object.")
            description = item.get("description")
            rationale = item.get("rationale")
            category = str(item.get("category", "OTHER")).upper()
            severity = str(item.get("severity", "MEDIUM")).upper()
            if (
                not isinstance(description, str)
                or not description.strip()
                or len(description) > 2000
            ):
                raise ValueError("Finding description is missing or invalid.")
            if (
                not isinstance(rationale, str)
                or not rationale.strip()
                or len(rationale) > 3000
            ):
                raise ValueError("Finding rationale is missing or invalid.")
            if category not in CATEGORIES or severity not in SEVERITIES:
                raise ValueError("Finding category or severity is unsupported.")
            confidence = item.get("confidence")
            if confidence is not None and (
                not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1
            ):
                raise ValueError("Finding confidence must be between 0 and 1.")
            refs = []
            for ref in item.get("evidence_refs", []):
                if not isinstance(ref, dict):
                    raise ValueError("Evidence reference must be an object.")
                source_id, version = ref.get("source_id"), ref.get("source_version")
                if not isinstance(source_id, str) or not isinstance(version, str):
                    raise ValueError("Evidence reference requires source and exact version.")
                if (source_id, version) not in allowed_evidence:
                    raise ValueError(
                        "Finding references evidence outside the pinned assessment snapshot."
                    )
                refs.append(EvidenceRef(source_id, version, ref.get("location")))
            findings.append(
                Finding(
                    finding_id=str(uuid4()),
                    description=description.strip(),
                    category=category,
                    severity=severity,
                    rationale=rationale.strip(),
                    confidence=confidence,
                    evidence_refs=tuple(refs),
                    next_action=item.get("next_action"),
                )
            )
        return tuple(findings)
