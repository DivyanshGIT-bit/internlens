"""Tests for skill extraction guards, TF-IDF matching, persistence, and LLM fallback."""

from __future__ import annotations

import httpx
import pytest

from app.services.matcher import get_matcher
from app.services.skill_extractor import extract_skills


def test_skill_extractor_false_positive_guards() -> None:
    text = (
        "B.Tech in C.S.E. working in R&D. Built APIs with Node.js, ReactJS, Postgres, "
        "and embedded firmware in C/C++ with CAN bus. We can go fast."
    )
    skills = extract_skills(text)
    assert "node.js" in skills
    assert "javascript" not in skills  # .js suffix must not trigger 'javascript' alias
    assert "react" in skills
    assert "postgresql" in skills
    assert "c" in skills and "c++" in skills
    assert "can" in skills
    assert "go" not in skills
    assert "r" not in skills


def test_tfidf_matcher_edge_cases() -> None:
    matcher = get_matcher("tfidf")
    empty = matcher.match("the and of", "is are was")
    assert empty.score == 0.0
    assert empty.similarity == 0.0

    no_skills = matcher.match("campus robotics logistics", "campus club logistics coordinator")
    assert no_skills.matched_skills == []
    assert no_skills.missing_skills == []
    assert no_skills.score > 0.0

    with pytest.raises(ValueError, match="Unsupported matcher provider"):
        get_matcher("unknown-provider")


@pytest.mark.asyncio
async def test_match_preview_and_llm_unconfigured(client: httpx.AsyncClient) -> None:
    preview = await client.post(
        "/api/v1/match/preview",
        json={
            "resume_text": "Python FastAPI PostgreSQL Docker Git",
            "job_description": "Seeking intern with Python, FastAPI, PostgreSQL, Kubernetes, Redis.",
        },
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert 0.0 <= body["score"] <= 100.0
    assert body["provider"] == "tfidf"
    assert set(body["matched_skills"]) == {"fastapi", "postgresql", "python"}
    assert set(body["missing_skills"]) == {"kubernetes", "redis"}

    missing_source = await client.post(
        "/api/v1/match/preview",
        json={"job_description": "Python"},
    )
    assert missing_source.status_code == 422

    llm_resp = await client.post(
        "/api/v1/match/preview",
        json={
            "resume_text": "Python FastAPI",
            "job_description": "Python FastAPI",
            "provider": "llm",
        },
    )
    assert llm_resp.status_code == 501
    assert llm_resp.json()["error"]["code"] == "not_implemented"


@pytest.mark.asyncio
async def test_persisted_match_and_resume_delete_sets_null(client: httpx.AsyncClient) -> None:
    res = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("cv.txt", b"Python FastAPI PostgreSQL Docker Git", "text/plain")},
    )
    resume_id = res.json()["id"]

    app_empty_jd = await client.post(
        "/api/v1/applications",
        json={"company": "NoJD", "role": "Intern"},
    )
    assert (
        await client.post(
            f"/api/v1/applications/{app_empty_jd.json()['id']}/match",
            json={"resume_id": resume_id},
        )
    ).status_code == 400

    app_resp = await client.post(
        "/api/v1/applications",
        json={
            "company": "FinTech Inc",
            "role": "Backend Intern",
            "job_description": "Python FastAPI PostgreSQL Docker Kubernetes Redis",
        },
    )
    app_id = app_resp.json()["id"]

    match_resp = await client.post(
        f"/api/v1/applications/{app_id}/match",
        json={"resume_id": resume_id},
    )
    assert match_resp.status_code == 200, match_resp.text
    matched_app = match_resp.json()["application"]
    assert matched_app["last_resume_id"] == resume_id
    assert matched_app["match_score"] > 0
    assert set(matched_app["missing_skills"]) == {"kubernetes", "redis"}

    # Deleting the resume preserves match_score while clearing last_resume_id (SET NULL)
    assert (await client.delete(f"/api/v1/resumes/{resume_id}")).status_code == 204
    after = (await client.get(f"/api/v1/applications/{app_id}")).json()
    assert after["last_resume_id"] is None
    assert after["match_score"] == matched_app["match_score"]
