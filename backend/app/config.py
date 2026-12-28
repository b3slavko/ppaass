from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "PPAASS"
    environment: str = "local"
    local_analyst_id: str = "analyst-local"
    local_project_id: str = "project-local"
    database_url: str = "postgresql+psycopg://ppaass:ppaass@localhost:5432/ppaass"
    pdf_corpus_dir: str = "./data/approved-pdf-corpus"
    document_storage_dir: str = "./data/documents"
    document_max_bytes: int = 20_000_000
    document_max_pages: int = 250
    knowledge_autonomy_profile: Literal["risk_based"] = "risk_based"
    # V2 is a controlled MOCK-only opt-in. V3/V4 are in-process test-only;
    # the Literal deliberately rejects external v3/v4 configuration.
    knowledge_policy_version: Literal["v1", "v2"] = "v1"
    ai_live_authorized: bool = False
    ai_coach_model: str | None = None
    ai_extractor_model: str | None = None
    ai_extractor_temperature: float | None = None
    ai_extractor_reasoning_effort: str | None = None
    ai_quality_model: str | None = None
    ai_coach_temperature: float | None = None
    ai_quality_temperature: float | None = None
    ai_coach_reasoning_effort: str | None = None
    ai_quality_reasoning_effort: str | None = None
    ai_automated_test: bool = False
    ai_test_request_limit: int | None = None
    ai_test_run_id: str | None = None
    ai_mode: str = "mock"
    ai_data_class: str = "unclassified"
    ai_model: str = "gpt-4.1-mini"
    ai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str | None = None
    ai_temperature: float | None = None
    ai_reasoning_effort: str | None = None

    model_config = SettingsConfigDict(
        env_prefix="PPAASS_", env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8-sig", env_ignore_empty=False, extra="ignore",
        hide_input_in_errors=True,
    )

    @property
    def knowledge_mode_compatible(self) -> bool:
        return self.knowledge_policy_version == "v1" or (
            self.knowledge_policy_version in ("v2", "v3", "v4")
            and self.ai_mode == "mock" and self.ai_live_authorized is False
        )

    @model_validator(mode="after")
    def validate_knowledge_mode(self):
        if not self.knowledge_mode_compatible:
            raise ValueError("Knowledge policy v2 requires MOCK and disabled LIVE authorization.")
        return self

    @classmethod
    def settings_customise_sources(
        cls, settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings,
    ):
        # The autonomy profile must reject an explicitly empty value. Preserve
        # the previous ignore-empty behavior for every other environment setting.
        def nonempty_except_profile(source):
            return lambda: {
                key: value for key, value in source().items()
                if value != "" or key in ("knowledge_autonomy_profile", "knowledge_policy_version")
            }

        return (
            init_settings, nonempty_except_profile(env_settings),
            nonempty_except_profile(dotenv_settings), file_secret_settings,
        )


settings = Settings()
