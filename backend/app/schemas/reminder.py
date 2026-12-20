"""Pydantic v2 schemas for reminders and deadline digest triggers."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.reminder import ReminderChannel, ReminderStatus
from app.schemas.common import UpcomingDeadlineItem


class ReminderCreate(BaseModel):
    """Payload to schedule a reminder linked to an application."""

    application_id: UUID
    remind_at: datetime
    channel: ReminderChannel = ReminderChannel.IN_APP
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def _strip_message(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Message cannot be blank.")
        return stripped


class ReminderUpdate(BaseModel):
    """Partial update payload for rescheduling, editing, or cancelling a reminder."""

    remind_at: datetime | None = None
    channel: ReminderChannel | None = None
    status: ReminderStatus | None = None
    message: str | None = Field(default=None, min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def _strip_message(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Message cannot be blank.")
        return stripped


class ReminderOut(BaseModel):
    """Serialized reminder record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    application_id: UUID
    remind_at: datetime
    channel: ReminderChannel
    status: ReminderStatus
    message: str
    sent_at: datetime | None = None


class ProcessDueRequest(BaseModel):
    """Options for triggering dispatch of due pending reminders."""

    dry_run: bool = False
    limit: int = Field(default=100, ge=1, le=500)


class ProcessDueItemResult(BaseModel):
    """Outcome for a single processed reminder."""

    reminder_id: UUID
    application_id: UUID
    channel: ReminderChannel
    status: ReminderStatus
    detail: str | None = None


class ProcessDueOut(BaseModel):
    """Summary returned by POST /api/v1/reminders/process-due."""

    checked_at: datetime
    dry_run: bool
    found: int
    sent: int
    failed: int
    results: list[ProcessDueItemResult] = Field(default_factory=list)


class DigestRequest(BaseModel):
    """Options for triggering a deadline digest run."""

    window_days: int = Field(default=7, ge=1, le=90)
    channel: ReminderChannel = ReminderChannel.CONSOLE
    dry_run: bool = False


class DigestOut(BaseModel):
    """Preview payload summarizing upcoming deadlines and pending reminders."""

    generated_at: datetime
    window_days: int
    upcoming_deadlines: list[UpcomingDeadlineItem] = Field(default_factory=list)
    pending_reminders: list[ReminderOut] = Field(default_factory=list)
    summary_text: str


class DigestRunOut(DigestOut):
    """Result returned by POST /api/v1/digests/run including dispatch status."""

    channel: ReminderChannel
    dry_run: bool
    dispatched: bool
    dispatch_detail: str | None = None
