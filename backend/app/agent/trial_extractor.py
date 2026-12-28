"""One bounded extraction attempt after a successful trial answer."""
import json
from dataclasses import asdict, replace
from importlib.resources import files

from app.agent.context import FINDING_REQUEST_SOURCE, TaskContext
from app.agent.trial_proposals import EXTRACTION_SCHEMA, validate_cards
from app.agent.trial_scope import SCOPE_SOURCE_ID
from app.ai.configuration import live_task
from app.ai.gateway import AIError, AIGateway, TaskModel
from app.config import settings

PROMPT = "knowledge-extractor-v10"
SCHEMA = "knowledge-cards-v3"
SYSTEM = files("app.agent").joinpath("extractor.md").read_text(encoding="utf-8")


def extraction_task() -> TaskModel:
    return replace(live_task(settings, "EXTRACTOR"), versions=(PROMPT, SCHEMA),
                   output_schema=EXTRACTION_SCHEMA)


def extract(context: TaskContext):
    current = context.segments[-1]
    memory = next((json.loads(s.content) for s in context.segments
                   if s.source_id == "trial-decisions-v3"), {})
    entries = {k: v for k, v in memory.items() if k in {"ANALYSIS", "PROCESS"}}
    activities = next((json.loads(s.content) for s in context.segments
                       if s.source_id == "trial-activities-v1"), [])
    payload = {"current": asdict(current), "analyst_memory": entries}
    coverage = next((json.loads(s.content) for s in context.segments
                     if s.source_id == "trial-knowledge-coverage-v1"), None)
    if coverage:
        payload["knowledge_context"] = coverage
    if activities:
        payload["activities"] = activities
    explicit = current.source_id == FINDING_REQUEST_SOURCE
    trace = {"prompt_version": PROMPT, "schema_version": SCHEMA,
             "sources": [current.source_id] + (["trial-decisions-v3"] if entries else [])}
    if coverage:
        trace["sources"].append("trial-knowledge-coverage-v1")
    if activities:
        trace["sources"].append("trial-activities-v1")
    scope = next((segment for segment in context.segments
                  if segment.source_id == SCOPE_SOURCE_ID), None)
    if scope:
        payload["scope"] = asdict(scope)
        trace["sources"].append(SCOPE_SOURCE_ID)
    try:
        task = extraction_task()
        result = AIGateway().invoke(task, SYSTEM, json.dumps(payload, ensure_ascii=False))
    except AIError as exc:
        return (), ("EXTRACTION_FAILED",), {
            **trace, "outcome": "failed", "error_code": exc.code,
            "diagnostic": exc.diagnostic, "invocation": exc.invocation,
        }
    try:
        obj = json.loads(result.content)
    except (ValueError, RecursionError):
        obj = None
    if not isinstance(obj, dict) or set(obj) != {"proposals"}:
        return (), ("EXTRACTION_FAILED",), {
            **trace, "outcome": "failed", "error_code": "INVALID_EXTRACTION",
            "invocation": result.metadata(task, "failed"),
        }
    details = []
    raw = obj["proposals"]
    cards, warnings = validate_cards(raw, current.content, entries, activities,
                                     diagnostics=details)
    validated = len(cards)
    if explicit:
        cards = tuple(card for card in cards
                      if card.area == "PROCESS" and card.category == "PROBLEM")
    outcome = "partial" if warnings else "success"
    return cards, warnings, {
        **trace, "outcome": outcome, "invocation": result.metadata(task, outcome),
        "validation": {"received": len(raw) if isinstance(raw, list) else None,
                       "validated": validated, "returned": len(cards), "issues": details},
    }
