"""Resume-vs-JD matcher package."""

from app.services.matcher.base import (
    BaseResumeMatcher,
    MatcherError,
    MatcherNotConfiguredError,
    MatchOutput,
)
from app.services.matcher.factory import get_matcher
from app.services.matcher.llm_matcher import LangChainLLMMatcher
from app.services.matcher.tfidf_matcher import TfIdfMatcher

__all__ = [
    "BaseResumeMatcher",
    "LangChainLLMMatcher",
    "MatchOutput",
    "MatcherError",
    "MatcherNotConfiguredError",
    "TfIdfMatcher",
    "get_matcher",
]
