"""Shared pagination, error envelope, and timestamp helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Normalize a datetime to timezone-aware UTC (handles naive SQLite values)."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


class Paginated(BaseModel, Generic[T]):
    """Generic paginated list response envelope."""

    items: list[T]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)


class ErrorDetail(BaseModel):
    """Structured error body returned by exception handlers."""

    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    """Top-level error envelope."""

    error: ErrorDetail


class UpcomingDeadlineItem(BaseModel):
    """Compact deadline summary reused by dashboard stats and digests."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company: str
    role: str
    stage: str
    deadline_at: datetime
    days_remaining: int
    match_score: float | None = None
