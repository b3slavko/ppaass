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

    model_config = SettingsConfigDict(env_prefix="PPAASS_", env_file=".env", extra="ignore")


settings = Settings()
