"""Application ORM model and stage enum."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONBType, UUIDType, utcnow

if TYPE_CHECKING:
    from app.models.reminder import Reminder
    from app.models.resume import Resume


class ApplicationStage(str, Enum):
    """Pipeline stages for tracked internship/job applications."""

    SAVED = "saved"
    APPLIED = "applied"
    OA = "oa"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"


_STAGE_VALUES_SQL = ", ".join(f"'{stage.value}'" for stage in ApplicationStage)


class Application(Base):
    """Internship or job application tracked by the student."""

    __tablename__ = "applications"
    __table_args__ = (
        CheckConstraint(f"stage IN ({_STAGE_VALUES_SQL})", name="valid_stage"),
        CheckConstraint(
            "match_score IS NULL OR (match_score >= 0 AND match_score <= 100)",
            name="valid_match_score",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=uuid.uuid4)
    company: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(200), nullable=False)
    location: Mapped[str | None] = mapped_column(String(160), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    stage: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=ApplicationStage.SAVED.value,
        server_default=ApplicationStage.SAVED.value,
        index=True,
    )
    deadline_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    job_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    match_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    missing_skills: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType,
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    last_resume: Mapped[Resume | None] = relationship(back_populates="applications")
    reminders: Mapped[list[Reminder]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Application id={self.id} company={self.company!r} role={self.role!r} stage={self.stage!r}>"
