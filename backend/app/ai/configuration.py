from dataclasses import replace

from app.ai.gateway import AIError, ProviderCapabilityRegistry, TaskModel
from app.config import Settings
from app.quality.contract import PROMPT, QUALITY_SCHEMA, SCHEMA_VERSION


def live_task(config: Settings, task_type: str) -> TaskModel:
    if (
        config.knowledge_policy_version != "v1"
        or config.ai_mode != "live"
        or not config.ai_live_authorized
        or config.ai_data_class not in {"synthetic", "test"}
        or config.ai_base_url.rstrip("/") != "https://api.openai.com/v1"
        or not (config.openai_api_key or "").strip()
    ):
        raise AIError("AI_NOT_CONFIGURED", "Live AI configuration or authorization is missing.")
    if task_type not in {"COACH", "QUALITY_REVIEW", "EXTRACTOR"}:
        raise AIError("AI_NOT_CONFIGURED", "Unknown AI task.")
    prefix = {"COACH": "ai_coach", "QUALITY_REVIEW": "ai_quality",
              "EXTRACTOR": "ai_extractor"}[task_type]
    temperature = getattr(config, prefix + "_temperature")
    task = TaskModel(
        task_type, "openai", getattr(config, prefix + "_model") or config.ai_model,
        config.ai_base_url, config.openai_api_key,
        config.ai_temperature if temperature is None else temperature,
        getattr(config, prefix + "_reasoning_effort") or config.ai_reasoning_effort,
    )
    if task_type == "QUALITY_REVIEW":
        task = replace(task, versions=(PROMPT, SCHEMA_VERSION), output_schema=QUALITY_SCHEMA)
    ProviderCapabilityRegistry().validate(task)
    return task
