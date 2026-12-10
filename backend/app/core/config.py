"""Application configuration loaded from environment variables / .env.

No secrets are hardcoded. Copy `.env.example` (project root) to `.env` and edit.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ScamShield AI"
    app_version: str = "1.0.0"
    environment: str = "development"

    # Database (SQLite by default; any SQLAlchemy URL works, e.g. postgresql+psycopg://...)
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'scamshield.db').as_posix()}"

    # CORS: comma separated origins
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # ML artefacts
    model_path: str = str(BACKEND_DIR / "trained_models" / "fraud_model.joblib")
    metrics_path: str = str(BACKEND_DIR / "trained_models" / "metrics.json")

    # Rule + scoring configuration
    rules_path: str = str(BACKEND_DIR / "app" / "config" / "fraud_rules.json")
    scoring_path: str = str(BACKEND_DIR / "app" / "config" / "scoring_config.json")

    # Input limits
    max_text_chars: int = 20000
    max_upload_mb: float = 5.0
    max_bulk_rows: int = 500

    # Optional LLM for the AI Assistant. Leave empty to use the local rule-based assistant.
    llm_provider: str = ""  # "anthropic" or "openai"
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    llm_model: str = ""

    log_level: str = "INFO"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
