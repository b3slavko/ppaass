"""One bounded extraction attempt after a successful trial answer."""
import json
from dataclasses import asdict, replace
from importlib.resources import files

from app.agent.context import TaskContext
from app.agent.trial_proposals import EXTRACTION_SCHEMA, validate_cards
from app.ai.configuration import live_task
from app.ai.gateway import AIError, AIGateway, TaskModel
from app.config import settings

PROMPT = "knowledge-extractor-v2"
SCHEMA = "knowledge-cards-v1"
SYSTEM = files("app.agent").joinpath("extractor.md").read_text(encoding="utf-8")


def extraction_task() -> TaskModel:
    return replace(live_task(settings, "EXTRACTOR"), versions=(PROMPT, SCHEMA),
                   output_schema=EXTRACTION_SCHEMA)


def extract(context: TaskContext):
    current = context.segments[-1]
    memory = next((json.loads(s.content) for s in context.segments
                   if s.source_id == "trial-decisions-v3"), {})
    entries = {k: v for k, v in memory.items() if k in {"ANALYSIS", "PROCESS"}}
    payload = {"current": asdict(current), "analyst_memory": entries}
    trace = {"prompt_version": PROMPT, "schema_version": SCHEMA,
             "sources": ["analyst"] + (["trial-decisions-v3"] if entries else [])}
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
    cards, warnings = validate_cards(obj["proposals"], current.content, entries)
    outcome = "partial" if warnings else "success"
    return cards, warnings, {**trace, "outcome": outcome,
                             "invocation": result.metadata(task, outcome)}
