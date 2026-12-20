"""Pydantic v2 schemas for tracked internship/job applications."""

from __future__ import annotations

from datetime import datetime
from urllib.parse import urlparse
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.application import ApplicationStage
from app.schemas.common import UpcomingDeadlineItem


def _validate_http_url(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    if not stripped:
        return None
    parsed = urlparse(stripped)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("source_url must be a valid http:// or https:// URL.")
    return stripped


class ApplicationBase(BaseModel):
    company: str = Field(min_length=1, max_length=160)
    role: str = Field(min_length=1, max_length=200)
    location: str | None = Field(default=None, max_length=160)
    source_url: str | None = Field(default=None, max_length=1024)
    stage: ApplicationStage = ApplicationStage.SAVED
    deadline_at: datetime | None = None
    job_description: str | None = None
    notes: str | None = None

    @field_validator("company", "role")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field cannot be blank.")
        return stripped

    @field_validator("location")
    @classmethod
    def _strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("source_url")
    @classmethod
    def _check_url(cls, value: str | None) -> str | None:
        return _validate_http_url(value)


class ApplicationCreate(ApplicationBase):
    """Payload to create a new tracked application."""


class ApplicationUpdate(BaseModel):
    """Partial update payload for editing or moving an application across stages."""

    company: str | None = Field(default=None, min_length=1, max_length=160)
    role: str | None = Field(default=None, min_length=1, max_length=200)
    location: str | None = Field(default=None, max_length=160)
    source_url: str | None = Field(default=None, max_length=1024)
    stage: ApplicationStage | None = None
    deadline_at: datetime | None = None
    job_description: str | None = None
    match_score: float | None = Field(default=None, ge=0.0, le=100.0)
    missing_skills: list[str] | None = None
    notes: str | None = None

    @field_validator("company", "role")
    @classmethod
    def _strip_non_empty(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field cannot be blank.")
        return stripped

    @field_validator("location")
    @classmethod
    def _strip_location(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("source_url")
    @classmethod
    def _check_url(cls, value: str | None) -> str | None:
        return _validate_http_url(value)


class ApplicationOut(BaseModel):
    """Serialized application record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company: str
    role: str
    location: str | None = None
    source_url: str | None = None
    stage: ApplicationStage
    deadline_at: datetime | None = None
    job_description: str | None = None
    match_score: float | None = None
    missing_skills: list[str] = Field(default_factory=list)
    notes: str | None = None
    last_resume_id: UUID | None = None
    reminder_count: int = 0
    created_at: datetime
    updated_at: datetime


class ApplicationStatsOut(BaseModel):
    """Dashboard summary metrics across all applications."""

    total_applications: int = 0
    active_applications: int = 0
    by_stage: dict[str, int] = Field(default_factory=dict)
    average_match_score: float | None = None
    due_soon_count: int = 0
    due_within_days: int = 7
    upcoming_deadlines: list[UpcomingDeadlineItem] = Field(default_factory=list)
