"""Versioned provider output contract for quality candidates, not decisions."""

PROMPT = "quality-review-v4"
ARTIFACT_PROMPT = "quality-artifact-v5"
SCHEMA_VERSION = "quality-findings-v3"
CATEGORIES = {
    "OMISSION", "AMBIGUITY", "INCONSISTENCY", "CONTRADICTION",
    "RISK", "CONTROL_WEAKNESS", "RESPONSIBILITY", "IMPROVEMENT", "OTHER",
}
SEVERITIES = {"INFO", "LOW", "MEDIUM", "HIGH", "BLOCKER"}


def closed_object(properties):
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


EVIDENCE_SCHEMA = closed_object({
    "source_id": {"type": "string", "minLength": 1},
    "source_version": {"type": "string", "minLength": 1},
    "location": {"type": ["string", "null"]},
})
FINDING_SCHEMA = closed_object({
    "description": {"type": "string", "minLength": 1, "maxLength": 2000},
    "category": {"type": "string", "enum": sorted(CATEGORIES)},
    "severity": {"type": "string", "enum": sorted(SEVERITIES)},
    "rationale": {"type": "string", "minLength": 1, "maxLength": 3000},
    "confidence": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
    "evidence_refs": {"type": "array", "items": EVIDENCE_SCHEMA},
    "next_action": {"type": ["string", "null"]},
})
QUALITY_SCHEMA = closed_object({
    "findings": {"type": "array", "maxItems": 30, "items": FINDING_SCHEMA},
})
