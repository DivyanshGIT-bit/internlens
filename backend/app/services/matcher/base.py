"""Abstract interface and shared types for resume-vs-JD matchers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any


class MatcherError(Exception):
    """Base error raised during resume-vs-JD matching."""


class MatcherNotConfiguredError(MatcherError):
    """Raised when a matcher provider is missing credentials or optional packages."""


@dataclass(frozen=True, slots=True)
class MatchOutput:
    """Normalized output returned by any resume matcher backend."""

    score: float
    similarity: float
    skill_coverage: float
    matched_skills: list[str]
    missing_skills: list[str]
    provider: str
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize match output into a plain dictionary."""
        return asdict(self)


class BaseResumeMatcher(ABC):
    """Strategy interface implemented by TF-IDF and LLM-based matchers."""

    provider_name: str

    @abstractmethod
    def match(
        self,
        resume_text: str,
        job_description: str,
        *,
        resume_skills: Sequence[str] | None = None,
    ) -> MatchOutput:
        """Compare a resume against a job description and return a MatchOutput."""
