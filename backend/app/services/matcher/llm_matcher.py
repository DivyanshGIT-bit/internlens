"""Optional LangChain/LLM resume matcher adapter with lazy imports."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence

from app.core.config import settings
from app.services.matcher.base import (
    BaseResumeMatcher,
    MatcherError,
    MatcherNotConfiguredError,
    MatchOutput,
)
from app.services.skill_extractor import extract_skills, normalize_skills

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)

_SYSTEM_PROMPT = (
    "You are a concise technical recruiter assistant for B.Tech. students. "
    "Compare the resume and job description and respond ONLY with valid JSON containing keys: "
    "score (float 0-100), similarity (float 0-1), skill_coverage (float 0-1), "
    "matched_skills (list of lowercase strings), missing_skills (list of lowercase strings), "
    "explanation (short 1-2 sentence string)."
)


def _strip_json_fences(raw: str) -> str:
    return _CODE_FENCE_RE.sub("", raw.strip()).strip()


class LangChainLLMMatcher(BaseResumeMatcher):
    """LLM-ready matcher implementing BaseResumeMatcher via optional LangChain packages."""

    provider_name = "llm"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = (api_key if api_key is not None else settings.llm_api_key) or ""
        self.model = (model if model is not None else settings.llm_model) or "gpt-4o-mini"

    def _load_chat_client(self):
        if not self.api_key.strip():
            raise MatcherNotConfiguredError(
                "LLM matcher requires LLM_API_KEY to be set. "
                "Switch MATCHER_PROVIDER=tfidf for offline matching."
            )

        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise MatcherNotConfiguredError(
                "Optional LLM dependencies are not installed. "
                "Install them with: pip install -e '.[llm]'"
            ) from exc

        client = ChatOpenAI(
            api_key=self.api_key,
            model=self.model,
            temperature=0.0,
        )
        return client, SystemMessage, HumanMessage

    def match(
        self,
        resume_text: str,
        job_description: str,
        *,
        resume_skills: Sequence[str] | None = None,
    ) -> MatchOutput:
        client, system_message_cls, human_message_cls = self._load_chat_client()

        known_resume_skills = (
            normalize_skills(resume_skills)
            if resume_skills is not None
            else extract_skills(resume_text)
        )
        known_jd_skills = extract_skills(job_description)

        user_prompt = (
            f"Resume text:\n{resume_text}\n\n"
            f"Extracted resume skills: {known_resume_skills}\n\n"
            f"Job description:\n{job_description}\n\n"
            f"Extracted JD skills: {known_jd_skills}\n"
        )

        response = client.invoke(
            [system_message_cls(content=_SYSTEM_PROMPT), human_message_cls(content=user_prompt)]
        )
        raw_content = response.content if isinstance(response.content, str) else str(response.content)

        try:
            payload = json.loads(_strip_json_fences(raw_content))
        except json.JSONDecodeError as exc:
            raise MatcherError(f"LLM matcher returned invalid JSON: {exc}") from exc

        score = round(max(0.0, min(100.0, float(payload.get("score", 0.0)))), 2)
        similarity = round(max(0.0, min(1.0, float(payload.get("similarity", score / 100.0)))), 4)
        skill_coverage = round(
            max(0.0, min(1.0, float(payload.get("skill_coverage", score / 100.0)))), 4
        )
        matched_skills = normalize_skills(payload.get("matched_skills") or [])
        missing_skills = normalize_skills(payload.get("missing_skills") or [])
        explanation = str(payload.get("explanation") or "Matched via LLM provider.").strip()

        return MatchOutput(
            score=score,
            similarity=similarity,
            skill_coverage=skill_coverage,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            provider=self.provider_name,
            explanation=explanation,
        )
