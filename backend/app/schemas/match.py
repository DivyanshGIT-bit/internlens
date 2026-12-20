"""Pydantic v2 schemas for resume-vs-JD matching."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.schemas.application import ApplicationOut

MatcherProvider = Literal["tfidf", "llm"]


class MatchRequest(BaseModel):
    """Stateless match preview request accepting DB IDs or raw text."""

    resume_id: UUID | None = None
    resume_text: str | None = None
    application_id: UUID | None = None
    job_description: str | None = None
    provider: MatcherProvider | None = None

    @model_validator(mode="after")
    def _validate_sources(self) -> MatchRequest:
        has_resume = self.resume_id is not None or bool(
            self.resume_text and self.resume_text.strip()
        )
        if not has_resume:
            raise ValueError("Provide either 'resume_id' or non-empty 'resume_text'.")

        has_jd = self.application_id is not None or bool(
            self.job_description and self.job_description.strip()
        )
        if not has_jd:
            raise ValueError("Provide either 'application_id' or non-empty 'job_description'.")
        return self


class ApplicationMatchRequest(BaseModel):
    """Request to match a stored resume against an existing application and persist results."""

    resume_id: UUID
    provider: MatcherProvider | None = None


class MatchResultOut(BaseModel):
    """Structured resume-vs-JD match breakdown."""

    score: float = Field(ge=0.0, le=100.0)
    similarity: float = Field(ge=0.0, le=1.0)
    skill_coverage: float = Field(ge=0.0, le=1.0)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    provider: str
    explanation: str


class ApplicationMatchOut(BaseModel):
    """Response returned after persisting a match score onto an application."""

    application: ApplicationOut
    match: MatchResultOut
