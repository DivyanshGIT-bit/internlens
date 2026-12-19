"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the InternLens backend API."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "InternLens API"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = True

    # Database: PostgreSQL 16 (asyncpg) by default, SQLite (aiosqlite) supported for quick local/tests
    database_url: str = Field(
        default="sqlite+aiosqlite:///./internlens.db",
        description="Async SQLAlchemy database URL",
    )

    # CORS (comma-separated origins)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # File upload guards
    max_upload_size_mb: int = Field(default=5, ge=1, le=50)

    # Resume matcher
    matcher_provider: Literal["tfidf", "llm"] = "tfidf"
    llm_api_key: str | None = None
    llm_model: str | None = None

    # Optional internal worker token (empty disables check for local dev)
    worker_api_key: str = ""

    # Digest & notifications
    digest_window_days: int = Field(default=7, ge=1, le=90)
    webhook_url: str | None = None

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()


settings = get_settings()
