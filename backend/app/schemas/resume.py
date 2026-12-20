"""Pydantic v2 schemas for student resumes."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResumeSummary(BaseModel):
    """Lightweight resume representation without bulky raw_text."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    file_name: str | None = None
    parsed_skills: list[str] = Field(default_factory=list)
    uploaded_at: datetime


class ResumeOut(ResumeSummary):
    """Full resume representation including extracted raw_text."""

    raw_text: str


class ResumeUpdate(BaseModel):
    """Partial update payload for renaming, editing skills, or re-parsing a resume."""

    title: str | None = Field(default=None, min_length=1, max_length=160)
    parsed_skills: list[str] | None = None
    reparse: bool = False

    @field_validator("title")
    @classmethod
    def _strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Title cannot be blank.")
        return stripped
