import json
from unittest.mock import patch

import pytest
from app.ai.gateway import AIError, OpenAICompatibleAdapter, TaskModel


class FakeResponse:
    headers = {"x-request-id": "req-test"}

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return json.dumps(self.payload).encode()


def task():
    return TaskModel(
        "QUALITY_REVIEW",
        "openai",
        "test-model",
        "https://api.openai.com/v1",
        "test-secret",
    )


@patch("app.ai.gateway.urlopen")
def test_openai_compatible_adapter_sends_request_and_normalizes_usage(urlopen):
    urlopen.return_value = FakeResponse(
        {
            "choices": [{"message": {"content": '{"findings": []}'}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        }
    )
    result = OpenAICompatibleAdapter().complete(task(), "system", "synthetic")
    request = urlopen.call_args.args[0]
    assert request.full_url.endswith("/chat/completions")
    assert request.get_header("Authorization") == "Bearer test-secret"
    assert result.usage["total_tokens"] == 15
    assert result.request_id == "req-test"


@patch("app.ai.gateway.urlopen")
def test_provider_refusal_is_explicit(urlopen):
    urlopen.return_value = FakeResponse(
        {"choices": [{"message": {"refusal": "unsafe", "content": ""}}]}
    )
    with pytest.raises(AIError, match="refused"):
        OpenAICompatibleAdapter().complete(task(), "s", "u")


@patch("app.ai.gateway.urlopen")
def test_provider_timeout_is_unknown_outcome(urlopen):
    urlopen.side_effect = TimeoutError()
    with pytest.raises(AIError) as error:
        OpenAICompatibleAdapter().complete(task(), "s", "u")
    assert error.value.code == "AI_UNKNOWN_OUTCOME"
    assert error.value.diagnostic == "PROVIDER_TIMEOUT"
    assert error.value.invocation["outcome"] == "failed"
    assert error.value.invocation["request_id"] is None
    assert "usage" not in error.value.invocation


def test_live_adapter_requires_key():
    with pytest.raises(AIError):
        OpenAICompatibleAdapter().complete(
            TaskModel(
                "T", "openai", "m", "https://api.openai.com/v1", None
            ),
            "s",
            "u",
        )


@patch("app.ai.gateway.urlopen")
def test_trial_and_quality_requests_use_strict_schema(urlopen):
    from dataclasses import replace

    from app.agent.context import ContextSegment, TaskContext
    from app.agent.trial_coach import trial_reply

    urlopen.return_value = FakeResponse({
        "choices": [{"finish_reason": "stop", "message": {
            "content": '{"reply":"ok","references":[],"extract_knowledge":false}'}}]})
    coach = replace(task(), model="gpt-4.1-mini", task_type="COACH")
    context = TaskContext("p", "a", "TRIAL", (ContextSegment("analyst", "1", "m"),), "c")
    trial_reply(context, coach)
    fmt = json.loads(urlopen.call_args.args[0].data)["response_format"]
    assert fmt["type"] == "json_schema" and fmt["json_schema"]["strict"] is True
    schema = fmt["json_schema"]["schema"]
    assert schema["required"] == ["reply", "extract_knowledge", "references"]
    from app.agent.trial_proposals import EXTRACTION_SCHEMA
    extractor = replace(coach, task_type="EXTRACTOR", output_schema=EXTRACTION_SCHEMA,
                        versions=("knowledge-extractor-v1", "knowledge-cards-v1"))
    OpenAICompatibleAdapter().complete(extractor, "system", "test")
    fmt = json.loads(urlopen.call_args.args[0].data)["response_format"]
    assert fmt["json_schema"]["name"] == "pac_cards"
    schema = fmt["json_schema"]["schema"]
    card = schema["properties"]["proposals"]["items"]
    for obj in [schema, card]:
        assert obj["additionalProperties"] is False
        assert set(obj["required"]) == set(obj["properties"])
    assert set(card["required"]) == {
        "category", "topic", "text", "target_id", "recommendation", "conflict",
        "impact", "area", "status", "activity_id"
    }
    OpenAICompatibleAdapter().complete(coach, "system", "test")
    assert json.loads(urlopen.call_args.args[0].data)["response_format"] == {"type": "json_object"}
    from app.quality.contract import QUALITY_SCHEMA

    quality = replace(task(), model="gpt-4.1-mini", output_schema=QUALITY_SCHEMA)
    OpenAICompatibleAdapter().complete(quality, "system", "test")
    fmt = json.loads(urlopen.call_args.args[0].data)["response_format"]
    assert fmt["json_schema"]["name"] == "pac_quality_findings"
    assert fmt["json_schema"]["strict"] is True
    root = fmt["json_schema"]["schema"]
    finding = root["properties"]["findings"]["items"]
    evidence = finding["properties"]["evidence_refs"]["items"]
    for obj in [root, finding, evidence]:
        assert obj["additionalProperties"] is False
        assert set(obj["required"]) == set(obj["properties"])
    assert urlopen.call_count == 4


@pytest.mark.parametrize("reason", ["length", "content_filter"])
@patch("app.ai.gateway.urlopen")
def test_truncated_or_filtered_trial_never_returns_cards(urlopen, reason):
    from dataclasses import replace

    from app.agent.trial_coach import structured_task

    urlopen.return_value = FakeResponse({
        "choices": [{"finish_reason": reason, "message": {"content": "private text"}}],
        "usage": {"total_tokens": 96}})
    coach = structured_task(replace(task(), model="gpt-4.1-mini", task_type="COACH"))
    with pytest.raises(AIError) as err:
        OpenAICompatibleAdapter().complete(coach, "system", "test")
    assert err.value.invocation["usage"]["total_tokens"] == 96
    assert "private text" not in str(err.value.invocation)
    assert urlopen.call_count == 1


def test_unknown_snapshot_cannot_silently_fall_back_to_json_mode():
    from dataclasses import replace

    from app.agent.trial_coach import structured_task
    from app.ai.gateway import AIGateway

    coach = structured_task(replace(task(), model="gpt-4.1-unknown", task_type="COACH"))
    with patch("app.ai.gateway.urlopen") as send, pytest.raises(AIError) as err:
        AIGateway().invoke(coach, "system", "test")
    assert err.value.code == "AI_CAPABILITY_UNSUPPORTED"
    send.assert_not_called()
