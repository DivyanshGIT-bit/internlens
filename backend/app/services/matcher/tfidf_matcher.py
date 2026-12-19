"""Offline TF-IDF cosine similarity + B.Tech. skill overlap resume matcher."""

from __future__ import annotations

from collections.abc import Sequence

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.matcher.base import BaseResumeMatcher, MatchOutput
from app.services.skill_extractor import extract_skills, normalize_skills

# Preserves tokens like c++, c#, node.js, .net, ci/cd while trimming trailing periods/commas.
_TOKEN_PATTERN = r"(?u)(?<![a-zA-Z0-9_])\.?[a-zA-Z0-9][a-zA-Z0-9_+#./-]*[a-zA-Z0-9+#]|[a-zA-Z0-9]"


class TfIdfMatcher(BaseResumeMatcher):
    """Deterministic resume matcher combining TF-IDF similarity and skill coverage."""

    provider_name = "tfidf"

    def __init__(self, similarity_weight: float = 0.40, skill_weight: float = 0.60) -> None:
        if similarity_weight < 0 or skill_weight < 0:
            raise ValueError("Matcher weights must be non-negative.")
        total = similarity_weight + skill_weight
        if total == 0:
            raise ValueError("At least one matcher weight must be greater than zero.")
        self.similarity_weight = similarity_weight / total
        self.skill_weight = skill_weight / total

    def _compute_cosine_similarity(self, resume_text: str, job_description: str) -> float:
        if not resume_text.strip() or not job_description.strip():
            return 0.0

        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            token_pattern=_TOKEN_PATTERN,
            sublinear_tf=True,
        )
        try:
            matrix = vectorizer.fit_transform([resume_text, job_description])
        except ValueError:
            # Empty vocabulary (e.g. only stopwords or punctuation)
            return 0.0

        value = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return max(0.0, min(1.0, value))

    def match(
        self,
        resume_text: str,
        job_description: str,
        *,
        resume_skills: Sequence[str] | None = None,
    ) -> MatchOutput:
        similarity = self._compute_cosine_similarity(resume_text, job_description)

        resolved_resume_skills = (
            set(normalize_skills(resume_skills))
            if resume_skills is not None
            else set(extract_skills(resume_text))
        )
        jd_skills = set(extract_skills(job_description))

        matched = sorted(resolved_resume_skills & jd_skills)
        missing = sorted(jd_skills - resolved_resume_skills)

        if jd_skills:
            skill_coverage = len(matched) / len(jd_skills)
            combined = (
                self.similarity_weight * similarity + self.skill_weight * skill_coverage
            )
            explanation = (
                f"Matched {len(matched)} of {len(jd_skills)} detected JD skills "
                f"({skill_coverage * 100:.0f}% coverage) with "
                f"{similarity * 100:.0f}% TF-IDF text similarity."
            )
            if missing:
                top_missing = ", ".join(missing[:5])
                suffix = f" (+{len(missing) - 5} more)" if len(missing) > 5 else ""
                explanation += f" Missing skills: {top_missing}{suffix}."
        else:
            skill_coverage = similarity
            combined = similarity
            explanation = (
                "No cataloged skills were detected in the job description; "
                f"score is based solely on TF-IDF text similarity ({similarity * 100:.0f}%)."
            )

        score = round(max(0.0, min(100.0, combined * 100.0)), 2)

        return MatchOutput(
            score=score,
            similarity=round(similarity, 4),
            skill_coverage=round(skill_coverage, 4),
            matched_skills=matched,
            missing_skills=missing,
            provider=self.provider_name,
            explanation=explanation,
        )
