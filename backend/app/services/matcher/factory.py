"""Factory for selecting the active resume matcher backend."""

from __future__ import annotations

from app.core.config import settings
from app.services.matcher.base import BaseResumeMatcher
from app.services.matcher.llm_matcher import LangChainLLMMatcher
from app.services.matcher.tfidf_matcher import TfIdfMatcher


def get_matcher(provider: str | None = None) -> BaseResumeMatcher:
    """Instantiate a resume matcher by explicit name or `settings.matcher_provider`."""
    selected = (provider or settings.matcher_provider).strip().lower()

    if selected == "tfidf":
        return TfIdfMatcher()
    if selected == "llm":
        return LangChainLLMMatcher()

    raise ValueError(
        f"Unsupported matcher provider {selected!r}. Expected 'tfidf' or 'llm'."
    )
