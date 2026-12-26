from pathlib import Path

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
        env_file_encoding="utf-8-sig", env_ignore_empty=True, extra="ignore",
        hide_input_in_errors=True,
    )


settings = Settings()
