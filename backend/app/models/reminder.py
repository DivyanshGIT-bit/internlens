"""Reminder ORM model and channel/status enums."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDType

if TYPE_CHECKING:
    from app.models.application import Application


class ReminderChannel(str, Enum):
    """Supported delivery channels for application reminders."""

    IN_APP = "in_app"
    CONSOLE = "console"
    EMAIL = "email"
    WEBHOOK = "webhook"


class ReminderStatus(str, Enum):
    """Lifecycle states for a scheduled reminder."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"


_CHANNEL_VALUES_SQL = ", ".join(f"'{ch.value}'" for ch in ReminderChannel)
_STATUS_VALUES_SQL = ", ".join(f"'{st.value}'" for st in ReminderStatus)


class Reminder(Base):
    """Deadline or follow-up reminder attached to an application."""

    __tablename__ = "reminders"
    __table_args__ = (
        CheckConstraint(f"channel IN ({_CHANNEL_VALUES_SQL})", name="valid_channel"),
        CheckConstraint(f"status IN ({_STATUS_VALUES_SQL})", name="valid_status"),
        Index("ix_reminders_status_remind_at", "status", "remind_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    remind_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    channel: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=ReminderChannel.IN_APP.value,
        server_default=ReminderChannel.IN_APP.value,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=ReminderStatus.PENDING.value,
        server_default=ReminderStatus.PENDING.value,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped[Application] = relationship(back_populates="reminders")

    def __repr__(self) -> str:
        return (
            f"<Reminder id={self.id} application_id={self.application_id} "
            f"status={self.status!r} remind_at={self.remind_at!r}>"
        )
