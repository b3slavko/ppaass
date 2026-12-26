"""Versioned provider output contract for quality candidates, not decisions."""

PROMPT = "quality-review-v2"
ARTIFACT_PROMPT = "quality-artifact-v3"
SCHEMA_VERSION = "quality-findings-v2"
CATEGORIES = {
    "OMISSION", "AMBIGUITY", "INCONSISTENCY", "CONTRADICTION",
    "RISK", "CONTROL_WEAKNESS", "RESPONSIBILITY", "IMPROVEMENT", "OTHER",
}
SEVERITIES = {"INFO", "LOW", "MEDIUM", "HIGH", "BLOCKER"}


def closed_object(properties):
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


EVIDENCE_SCHEMA = closed_object({
    "source_id": {"type": "string"},
    "source_version": {"type": "string"},
    "location": {"type": ["string", "null"]},
})
FINDING_SCHEMA = closed_object({
    "description": {"type": "string"},
    "category": {"type": "string", "enum": sorted(CATEGORIES)},
    "severity": {"type": "string", "enum": sorted(SEVERITIES)},
    "rationale": {"type": "string"},
    "confidence": {"type": ["number", "null"]},
    "evidence_refs": {"type": "array", "items": EVIDENCE_SCHEMA},
    "next_action": {"type": ["string", "null"]},
})
QUALITY_SCHEMA = closed_object({
    "findings": {"type": "array", "items": FINDING_SCHEMA},
})
