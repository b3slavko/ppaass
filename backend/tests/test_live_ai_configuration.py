import pytest
from app.ai.configuration import live_task
from app.ai.gateway import AIError
from app.config import Settings


def test_live_requires_authorization():
    with pytest.raises(AIError):
        live_task(Settings(ai_mode="live"), "COACH")


def test_task_override_and_endpoint_guard():
    config = Settings(ai_mode="live", ai_live_authorized=True,
                      ai_data_class="synthetic", openai_api_key="test",
                      ai_coach_model="gpt-4.1-mini")
    assert live_task(config, "COACH").model == "gpt-4.1-mini"
    config.ai_base_url = "https://example.com/v1"
    with pytest.raises(AIError):
        live_task(config, "COACH")
