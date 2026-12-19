"""Resume ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONBType, UUIDType, utcnow

if TYPE_CHECKING:
    from app.models.application import Application


class Resume(Base):
    """Uploaded student resume with extracted text and normalized skills."""

    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_skills: Mapped[list[str]] = mapped_column(JSONBType, nullable=False, default=list)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    applications: Mapped[list[Application]] = relationship(
        back_populates="last_resume",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Resume id={self.id} title={self.title!r}>"
