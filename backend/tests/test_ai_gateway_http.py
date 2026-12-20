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


def test_live_adapter_requires_key():
    with pytest.raises(AIError):
        OpenAICompatibleAdapter().complete(
            TaskModel(
                "T", "openai", "m", "https://api.openai.com/v1", None
            ),
            "s",
            "u",
        )
