"""Provider-neutral AI Gateway with an OpenAI-compatible HTTP adapter."""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


class AIError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class TaskModel:
    task_type: str
    provider: str
    model: str
    base_url: str
    api_key: str | None
    temperature: float | None = None
    reasoning_effort: str | None = None
    config_version: str = "prototype-v1"
    versions: tuple[str, str] | None = None


@dataclass(frozen=True)
class AIResult:
    content: str
    provider: str
    model: str
    prompt_version: str
    schema_version: str
    request_id: str | None
    duration_ms: int
    usage: dict[str, int | float | None]


@dataclass(frozen=True)
class ModelCapabilities:
    temperature: bool
    reasoning_effort: bool
    version: str = "configured-v1"


class ProviderCapabilityRegistry:
    """Explicit capability profiles; unknown capability is never assumed supported."""

    def resolve(self, provider: str, model: str) -> ModelCapabilities:
        if provider == "openai" and model.startswith("gpt-4.1"):
            return ModelCapabilities(temperature=True, reasoning_effort=False)
        if provider == "fake":
            return ModelCapabilities(temperature=True, reasoning_effort=True)
        raise AIError(
                "AI_CAPABILITY_UNKNOWN",
                "No configured capability profile for provider/model.",
            )

    def validate(self, task: TaskModel) -> ModelCapabilities:
        profile = self.resolve(task.provider, task.model)
        if task.temperature is not None and not profile.temperature:
            raise AIError(
                "AI_CAPABILITY_UNSUPPORTED",
                "Selected model does not support temperature.",
            )
        if task.reasoning_effort is not None and not profile.reasoning_effort:
            raise AIError(
                "AI_CAPABILITY_UNSUPPORTED",
                "Selected model does not support reasoning effort.",
            )
        return profile


class OpenAICompatibleAdapter:
    """Only this adapter performs provider network I/O; no SDK types escape."""

    def complete(
        self, task: TaskModel, system: str, user: str, timeout: float = 45
    ) -> AIResult:
        if not task.api_key:
            raise AIError("AI_NOT_CONFIGURED", "Live AI mode requires an API key.")
        payload: dict[str, Any] = {
            "model": task.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
        }
        if task.temperature is not None:
            payload["temperature"] = task.temperature
        body = json.dumps(payload).encode()
        request = Request(
            task.base_url.rstrip("/") + "/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {task.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        started = time.monotonic()
        try:
            with urlopen(request, timeout=timeout) as response:
                raw = response.read(2_000_001)
                request_id = response.headers.get("x-request-id")
        except HTTPError as exc:
            if exc.code == 401:
                raise AIError(
                    "AI_AUTHENTICATION_FAILED", "AI provider authentication failed."
                ) from exc
            if exc.code == 429:
                raise AIError(
                    "AI_RATE_LIMITED", "AI provider rate limited the request."
                ) from exc
            raise AIError(
                "AI_PROVIDER_FAILURE", f"AI provider returned HTTP {exc.code}."
            ) from exc
        except (TimeoutError, URLError, OSError) as exc:
            raise AIError(
                "AI_UNKNOWN_OUTCOME",
                "AI request failed or timed out; provider outcome may be unknown.",
            ) from exc
        if len(raw) > 2_000_000:
            raise AIError(
                "AI_RESPONSE_TOO_LARGE",
                "AI provider response exceeded the prototype response limit.",
            )
        try:
            envelope = json.loads(raw)
            message = envelope["choices"][0]["message"]
            if not isinstance(message, dict):
                raise ValueError("invalid message")
            content = message.get("content")
            if message.get("refusal"):
                raise AIError("AI_REFUSAL", "AI provider refused the request.")
            if not isinstance(content, str) or not content.strip():
                raise ValueError("missing content")
        except AIError:
            raise
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            raise AIError(
                "AI_INVALID_PROVIDER_OUTPUT",
                "AI provider returned an invalid response envelope.",
            ) from exc
        usage_raw = envelope.get("usage") or {}
        if not isinstance(usage_raw, dict):
            raise AIError("AI_INVALID_PROVIDER_OUTPUT", "Invalid provider usage metadata.")
        usage = {
            "prompt_tokens": usage_raw.get("prompt_tokens"),
            "completion_tokens": usage_raw.get("completion_tokens"),
            "total_tokens": usage_raw.get("total_tokens"),
        }
        if any(value is not None and (type(value) is not int or value < 0)
               for value in usage.values()):
            raise AIError("AI_INVALID_PROVIDER_OUTPUT", "Invalid token usage.")
        duration = int((time.monotonic() - started) * 1000)
        logger.info(
            "ai_invocation provider=%s model=%s duration_ms=%s outcome=success",
            task.provider,
            task.model,
            duration,
        )
        prompt, schema = task.versions or (
            ("coach-v1", "coach-output-v1") if task.task_type == "COACH"
            else ("quality-review-v1", "quality-findings-v1")
        )
        return AIResult(
            content,
            task.provider,
            envelope.get("model") if isinstance(envelope.get("model"), str) else task.model,
            prompt, schema,
            request_id,
            duration,
            usage,
        )


class AIGateway:
    def __init__(
        self,
        adapter: OpenAICompatibleAdapter | None = None,
        capabilities: ProviderCapabilityRegistry | None = None,
    ):
        self.adapter = adapter or OpenAICompatibleAdapter()
        self.capabilities = capabilities or ProviderCapabilityRegistry()

    def invoke(self, task: TaskModel, system: str, user: str) -> AIResult:
        self.capabilities.validate(task)
        try:
            return self.adapter.complete(task, system, user)
        except AIError as exc:
            logger.warning(
                "ai_invocation provider=%s model=%s outcome=%s",
                task.provider,
                task.model,
                exc.code,
            )
            raise
