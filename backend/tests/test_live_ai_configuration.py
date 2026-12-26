import pytest
from app.ai.configuration import live_task
from app.ai.gateway import AIError
from app.config import Settings


def test_live_requires_authorization():
    with pytest.raises(AIError):
        live_task(Settings(ai_mode="live", ai_live_authorized=False), "COACH")


def test_task_override_and_endpoint_guard():
    config = Settings(ai_mode="live", ai_live_authorized=True,
                      ai_data_class="synthetic", openai_api_key="test",
                      ai_coach_model="gpt-4.1-mini")
    assert live_task(config, "COACH").model == "gpt-4.1-mini"
    config.ai_base_url = "https://example.com/v1"
    with pytest.raises(AIError):
        live_task(config, "COACH")


def test_local_dotenv_and_extractor_override(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text("PPAASS_AI_TEMPERATURE=\nPPAASS_AI_MODE=live\n"
                    "PPAASS_AI_DATA_CLASS=synthetic\nPPAASS_AI_LIVE_AUTHORIZED=true\n"
                    "PPAASS_AI_EXTRACTOR_MODEL=gpt-4.1-mini\nPPAASS_OPENAI_API_KEY=fixture\n")
    for name in ("AI_MODE", "AI_TEMPERATURE", "OPENAI_API_KEY", "AI_EXTRACTOR_MODEL",
                 "AI_DATA_CLASS", "AI_LIVE_AUTHORIZED"):
        monkeypatch.delenv("PPAASS_" + name, raising=False)
    config = Settings(_env_file=path)
    assert live_task(config, "EXTRACTOR").api_key == "fixture"
    assert config.ai_temperature is None
    monkeypatch.setenv("PPAASS_AI_MODE", "mock")
    with pytest.raises(AIError):
        live_task(Settings(_env_file=path), "EXTRACTOR")


def test_quality_requires_structured_output_capability():
    config = Settings(ai_mode="live", ai_live_authorized=True,
                      ai_data_class="synthetic", openai_api_key="test",
                      ai_quality_model="gpt-4.1-mini")
    task = live_task(config, "QUALITY_REVIEW")
    assert task.output_schema is not None
    assert task.versions == ("quality-review-v3", "quality-findings-v3")
    config.ai_quality_model = "gpt-4.1-unknown"
    with pytest.raises(AIError) as exc:
        live_task(config, "QUALITY_REVIEW")
    assert exc.value.code == "AI_CAPABILITY_UNSUPPORTED"
