"""Provider-neutral AI Gateway with an OpenAI-compatible HTTP adapter."""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from http.client import HTTPException
from threading import Lock
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

logger = logging.getLogger(__name__)


class AIError(RuntimeError):
    def __init__(self, code: str, message: str, *, diagnostic: str | None = None,
                 invocation: dict | None = None):
        super().__init__(message)
        self.code = code
        self.diagnostic = diagnostic
        self.invocation = invocation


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
    output_schema: dict | None = None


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

    def metadata(self, task: TaskModel, outcome: str) -> dict:
        return {"request_id": self.request_id, "duration_ms": self.duration_ms,
                "usage": self.usage, "outcome": outcome, "configured_model": task.model,
                "returned_model": self.model, "config_version": task.config_version}


@dataclass(frozen=True)
class ModelCapabilities:
    temperature: bool
    reasoning_effort: bool
    version: str = "configured-v1"
    structured_outputs: bool = False


class ProviderCapabilityRegistry:
    """Explicit capability profiles; unknown capability is never assumed supported."""

    def resolve(self, provider: str, model: str) -> ModelCapabilities:
        if provider == "openai" and model.startswith("gpt-4.1"):
            return ModelCapabilities(
                temperature=True, reasoning_effort=False,
                structured_outputs=model in {
                    f"gpt-4.1{size}{snapshot}" for size in ("", "-mini", "-nano")
                    for snapshot in ("", "-2025-04-14")
                },
            )
        if provider == "fake":
            return ModelCapabilities(temperature=True, reasoning_effort=True)
        raise AIError(
                "AI_CAPABILITY_UNKNOWN",
                "No configured capability profile for provider/model.",
            )

    def validate(self, task: TaskModel) -> ModelCapabilities:
        profile = self.resolve(task.provider, task.model)
        if task.output_schema is not None and not profile.structured_outputs:
            raise AIError("AI_CAPABILITY_UNSUPPORTED", "Strict JSON schema profile unavailable.")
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


_budget_lock = Lock()
_test_budget = None


def automated_test_budget():
    """One budget per isolated single-worker backend; manual mode is unlimited."""
    from app.ai.test_budget import TestRequestBudget
    from app.config import settings

    if not settings.ai_automated_test:
        return None
    if (settings.environment != "local" or settings.ai_mode != "live"
            or not settings.ai_live_authorized or settings.ai_data_class != "synthetic"):
        raise AIError("AI_NOT_CONFIGURED", "Authorized synthetic LIVE mode required for test.")
    if settings.ai_test_request_limit is None or settings.ai_test_request_limit < 1:
        raise AIError("AI_NOT_CONFIGURED", "Automated LIVE test requires a positive limit.")
    if not settings.ai_test_run_id:
        raise AIError("AI_NOT_CONFIGURED", "Automated LIVE test requires a run identifier.")
    global _test_budget
    with _budget_lock:
        if _test_budget is None:
            _test_budget = TestRequestBudget(settings.ai_test_request_limit)
        return _test_budget


class NoTestRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class OpenAICompatibleAdapter:
    """Only this adapter performs provider network I/O; no SDK types escape."""

    def __init__(self, *, experimental_budget=None):
        self._experimental_budget = experimental_budget

    def complete(
        self, task: TaskModel, system: str, user: str, timeout: float = 45
    ) -> AIResult:
        try:
            return self._complete(task, system, user, timeout)
        except AIError:
            if self._experimental_budget is not None:
                from app.ai.v4_live_guard import OperationBudget

                if isinstance(self._experimental_budget, OperationBudget):
                    self._experimental_budget.stop()
            raise

    def _complete(
        self, task: TaskModel, system: str, user: str, timeout: float
    ) -> AIResult:
        experimental = self._experimental_budget
        if experimental is not None:
            from app.ai.v4_live_guard import OperationBudget
            from app.config import settings

            if (not isinstance(experimental, OperationBudget)
                    or settings.ai_automated_test or settings.environment != "local"
                    or settings.ai_mode != "mock" or settings.ai_live_authorized
                    or task.task_type != "EVIDENCE_SYNTHESIS"
                    or task.provider != "openai"
                    or task.base_url != "https://api.openai.com/v1"
                    or task.output_schema is None):
                raise AIError("V4_CONSENT_DENIED", "Experimental transport is not authorized.")
            experimental.authorize(task, system, user)
        elif task.task_type == "EVIDENCE_SYNTHESIS":
            raise AIError("V4_CONSENT_DENIED", "Experimental budget is required.")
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
        if task.output_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": {
                    "EXTRACTOR": "pac_cards", "QUALITY_REVIEW": "pac_quality_findings",
                }.get(task.task_type, "pac_trial_reply"), "strict": True,
                    "schema": task.output_schema},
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
        budget = experimental if experimental is not None else automated_test_budget()
        if budget is not None:
            budget.reserve()
        started = time.monotonic()
        try:
            dispatch = build_opener(NoTestRedirect()).open if budget is not None else urlopen
            with dispatch(request, timeout=timeout) as response:
                raw = response.read(2_000_001)
                request_id = response.headers.get("x-request-id")
        except HTTPError as exc:
            if experimental is not None:
                experimental.stop()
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
        except (TimeoutError, URLError, OSError, HTTPException) as exc:
            if budget is not None:
                budget.stop()
            reason = exc.reason if isinstance(exc, URLError) else exc
            diagnostic = "PROVIDER_TIMEOUT" if isinstance(reason, TimeoutError) else (
                "PROVIDER_TRANSPORT_FAILURE"
            )
            raise AIError(
                "AI_UNKNOWN_OUTCOME",
                "AI request failed or timed out; provider outcome may be unknown.",
                diagnostic=diagnostic,
                invocation={"outcome": "failed", "request_id": None,
                            "duration_ms": int((time.monotonic() - started) * 1000),
                            "configured_model": task.model,
                            "config_version": task.config_version},
            ) from exc
        if len(raw) > 2_000_000:
            if experimental is not None:
                experimental.stop()
            raise AIError(
                "AI_RESPONSE_TOO_LARGE",
                "AI provider response exceeded the prototype response limit.",
            )
        duration = int((time.monotonic() - started) * 1000)
        metadata = {"request_id": request_id, "duration_ms": duration, "outcome": "failed",
                    "configured_model": task.model, "config_version": task.config_version}
        try:
            envelope = json.loads(raw)
            if not isinstance(envelope, dict):
                raise ValueError
        except (ValueError, RecursionError):
            raise AIError("AI_INVALID_PROVIDER_OUTPUT", "Invalid response envelope.",
                          diagnostic="INVALID_ENVELOPE", invocation=metadata) from None
        returned = envelope.get("model")
        if experimental is not None:
            experimental.check_returned_model(returned)
        metadata["returned_model"] = returned if isinstance(returned, str) else task.model
        usage_raw = envelope.get("usage")
        if usage_raw is None:
            usage_raw = {}
        if not isinstance(usage_raw, dict):
            raise AIError("AI_INVALID_PROVIDER_OUTPUT", "Invalid usage.",
                          diagnostic="INVALID_USAGE", invocation=metadata)
        keys = ("prompt_tokens", "completion_tokens", "total_tokens")
        usage = {k: usage_raw.get(k) for k in keys}
        if any(value is not None and (type(value) is not int or value < 0)
               for value in usage.values()):
            raise AIError("AI_INVALID_PROVIDER_OUTPUT", "Invalid token usage.",
                          diagnostic="INVALID_USAGE", invocation=metadata)
        metadata["usage"] = usage
        try:
            choice = envelope["choices"][0]
            message = choice["message"]
            if not isinstance(message, dict):
                raise ValueError
            if message.get("refusal") or choice.get("finish_reason") == "content_filter":
                raise AIError("AI_REFUSAL", "AI provider refused the request.", invocation=metadata)
            if (experimental is not None and choice.get("finish_reason") != "stop"
                    or task.output_schema and choice.get("finish_reason") not in (None, "stop")):
                raise AIError("AI_INVALID_PROVIDER_OUTPUT", "Incomplete response.",
                              diagnostic="INCOMPLETE_RESPONSE", invocation=metadata)
            content = message.get("content")
            if not isinstance(content, str) or not content.strip():
                raise ValueError
        except (ValueError, KeyError, TypeError, IndexError):
            raise AIError("AI_INVALID_PROVIDER_OUTPUT", "Invalid response envelope.",
                          diagnostic="INVALID_ENVELOPE", invocation=metadata) from None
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
