"""LIVE metadata boundary, separate from the unchanged MOCK event format."""
import re

from app.agent.evidence_first import checksum, digest, fail, integer, string
from app.agent.evidence_live_asis import WIRE_V5
from app.agent.evidence_live_extract import VERSIONS, extract_request
from app.agent.evidence_live_inline import WIRE_V6, WIRE_V7, WIRE_V8, live_context
from app.agent.evidence_live_output import WIRE_V3, WIRE_V4
from app.agent.evidence_live_split import WIRE_V9, request
from app.ai.v4_live_guard import identifier
from app.ai.v4_live_preflight import WIRE_V1, WIRE_V2, wire_contract

MODEL_PATTERN = r"gpt-4\.1(?:-mini|-nano)?(?:-2025-04-14)?"
USAGE_KEYS = {"prompt_tokens", "completion_tokens", "total_tokens"}


def model_allowed(value):
    return isinstance(value, str) and re.fullmatch(MODEL_PATTERN, value)


def validate_stage(event):
    live = event["live"]
    if not isinstance(live, dict) or set(live) != {
        "version", "experiment_id", "consent_sha256", "bundle_sha256", "case", "repeat",
        "provider", "config_version", "allowed_models", "prompt_digest", "schema_digest",
        "context_digest", "temperature", "reasoning_effort",
    }:
        raise fail()
    as_is_versions = (WIRE_V3, WIRE_V4, WIRE_V5, WIRE_V6, WIRE_V7, WIRE_V8, WIRE_V9,
                      *VERSIONS)
    if (integer(live["version"], 1) != 1 or not identifier(live["experiment_id"])
            or not identifier(live["case"]) or integer(live["repeat"], 1) > 2
            or live["provider"] != "openai"
            or live["config_version"] not in (WIRE_V1, WIRE_V2, *as_is_versions)
            or (live["config_version"] in as_is_versions
                and event["pack"]["task"] != "AS_IS_DRAFT")
            or not identifier(event["operation_id"]) or not model_allowed(event["model"])
            or live["reasoning_effort"] is not None):
        raise fail()
    temp = live["temperature"]
    if temp is not None and (type(temp) not in (int, float) or not 0 <= temp <= 2):
        raise fail()
    checksum(live["consent_sha256"])
    checksum(live["bundle_sha256"])
    allowed = live["allowed_models"]
    if (not isinstance(allowed, list) or not 1 <= len(allowed) <= 4
            or not all(model_allowed(v) for v in allowed) or len(set(allowed)) != len(allowed)):
        raise fail()
    for model in allowed:
        if model.removesuffix("-2025-04-14") != event["model"].removesuffix("-2025-04-14"):
            raise fail()
        if event["model"].endswith("-2025-04-14") and model != event["model"]:
            raise fail()
    if live["config_version"] in (WIRE_V9, *VERSIONS):
        if live["config_version"] in VERSIONS:
            context, output, system = extract_request(event["pack"], live["config_version"])
            versions = VERSIONS[live["config_version"]]
        else:
            context, output, system = request(event["pack"], [])
            versions = ("asis-extract-live9", "asis-extract-output-v1")
        if ((event["prompt_version"], event["schema_version"]) != versions
                or live["prompt_digest"] != digest(system)
                or live["schema_digest"] != digest(output)
                or live["context_digest"] != digest(context)):
            raise fail()
        return
    prompt, schema, output, system = wire_contract(
        event["pack"]["task"], config_version=live["config_version"],
    )
    if ((event["prompt_version"], event["schema_version"]) != (prompt, schema)
            or live["prompt_digest"] != digest(system)
                or live["schema_digest"] != digest(output)
            or live["context_digest"] != digest(live_context(
                event["pack"], live["config_version"],
            ))):
        raise fail()


def validate_finish(stage, event):
    live = event["live"]
    if not isinstance(live, dict) or set(live) != {
        "attempt_ordinal", "request_id", "returned_model", "duration_ms", "usage",
        "response_digest", "error_code",
    }:
        raise fail()
    ordinal = live["attempt_ordinal"]
    if ordinal is not None and integer(ordinal, 1) > 12:
        raise fail()
    if live["request_id"] is not None:
        string(live["request_id"], 128)
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", live["request_id"]):
            raise fail()
    if live["returned_model"] is not None and live["returned_model"] not in (
        stage["live"]["allowed_models"]
    ):
        raise fail()
    if live["duration_ms"] is not None:
        integer(live["duration_ms"])
    if live["usage"] is not None:
        if not isinstance(live["usage"], dict) or set(live["usage"]) != USAGE_KEYS:
            raise fail()
        for value in live["usage"].values():
            if value is not None:
                integer(value)
    if live["response_digest"] is not None:
        checksum(live["response_digest"])
    if live["error_code"] is not None:
        string(live["error_code"], 64)
        if not re.fullmatch(r"[A-Z0-9_]+", live["error_code"]):
            raise fail()
    if event["status"] in ("DRAFT", "EXTRACTED") and (
        ordinal is None or live["returned_model"] is None or live["duration_ms"] is None
        or live["response_digest"] != event["output_digest"] or live["error_code"] is not None
    ):
        raise fail()
