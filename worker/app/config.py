"""Runtime configuration for the InternLens APScheduler worker."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    """Settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    backend_internal_url: str = Field(
        default="http://localhost:8000",
        description="Base URL for the InternLens FastAPI backend (http://backend:8000 in Docker).",
    )
    worker_api_key: str = Field(
        default="",
        description="Optional shared secret sent as X-Worker-Key header when non-empty.",
    )

    reminder_poll_seconds: int = Field(default=60, ge=5, le=86400)
    digest_cron: str = Field(
        default="0 9 * * *",
        description="5-field cron expression for daily deadline digests.",
    )
    digest_timezone: str = Field(default="Asia/Kolkata")
    digest_window_days: int = Field(default=7, ge=1, le=90)
    digest_channel: Literal["in_app", "console", "email", "webhook"] = "console"

    request_timeout_seconds: float = Field(default=15.0, ge=1.0, le=120.0)
    max_retries: int = Field(default=3, ge=1, le=10)
    retry_backoff_seconds: float = Field(default=2.0, ge=0.1, le=60.0)
    log_level: str = "INFO"

    @property
    def normalized_backend_url(self) -> str:
        return self.backend_internal_url.rstrip("/")

    @property
    def auth_headers(self) -> dict[str, str]:
        token = self.worker_api_key.strip()
        if not token:
            return {}
        return {"X-Worker-Key": token}


@lru_cache
def get_settings() -> WorkerSettings:
    """Return cached worker settings."""
    return WorkerSettings()


settings = get_settings()
