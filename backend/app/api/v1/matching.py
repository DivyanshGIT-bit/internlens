"""Resume-vs-JD matching preview and persistence endpoints."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.application import Application, ApplicationStage
from app.models.reminder import Reminder
from app.models.resume import Resume
from app.schemas.application import ApplicationOut
from app.schemas.match import (
    ApplicationMatchOut,
    ApplicationMatchRequest,
    MatchRequest,
    MatchResultOut,
)
from app.services.matcher import (
    MatcherError,
    MatcherNotConfiguredError,
    MatchOutput,
    get_matcher,
)

router = APIRouter(tags=["Matching"])


async def _run_matcher(
    resume_text: str,
    job_description: str,
    *,
    resume_skills: list[str] | None = None,
    provider: str | None = None,
) -> MatchOutput:
    try:
        matcher = get_matcher(provider)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    try:
        return await asyncio.to_thread(
            matcher.match,
            resume_text,
            job_description,
            resume_skills=resume_skills,
        )
    except MatcherNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc)) from exc
    except MatcherError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    "/match/preview",
    response_model=MatchResultOut,
    summary="Run a stateless resume-vs-JD match preview",
)
async def preview_match(
    payload: MatchRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MatchResultOut:
    """Score a resume against a job description without persisting results."""
    resume_skills: list[str] | None = None
    if payload.resume_id is not None:
        resume = await db.get(Resume, payload.resume_id)
        if resume is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
        resume_text = resume.raw_text
        resume_skills = list(resume.parsed_skills or [])
    else:
        resume_text = payload.resume_text or ""

    if payload.application_id is not None:
        application = await db.get(Application, payload.application_id)
        if application is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Application not found."
            )
        if not application.job_description or not application.job_description.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected application has no job_description to match against.",
            )
        job_description = application.job_description
    else:
        job_description = payload.job_description or ""

    result = await _run_matcher(
        resume_text,
        job_description,
        resume_skills=resume_skills,
        provider=payload.provider,
    )
    return MatchResultOut(**result.to_dict())


@router.post(
    "/applications/{application_id}/match",
    response_model=ApplicationMatchOut,
    summary="Match a resume against an application and persist the score",
)
async def match_application(
    application_id: UUID,
    payload: ApplicationMatchRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplicationMatchOut:
    """Compute resume-vs-JD match and persist match_score, missing_skills, and last_resume_id."""
    application = await db.get(Application, application_id)
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found."
        )
    if not application.job_description or not application.job_description.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Application must have a non-empty job_description before matching.",
        )

    resume = await db.get(Resume, payload.resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    result = await _run_matcher(
        resume.raw_text,
        application.job_description,
        resume_skills=list(resume.parsed_skills or []),
        provider=payload.provider,
    )

    application.match_score = result.score
    application.missing_skills = result.missing_skills
    application.last_resume_id = resume.id
    application.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(application)

    reminder_count = int(
        (
            await db.execute(
                select(func.count(Reminder.id)).where(Reminder.application_id == application.id)
            )
        ).scalar_one()
    )

    app_out = ApplicationOut(
        id=application.id,
        company=application.company,
        role=application.role,
        location=application.location,
        source_url=application.source_url,
        stage=ApplicationStage(application.stage),
        deadline_at=application.deadline_at,
        job_description=application.job_description,
        match_score=application.match_score,
        missing_skills=list(application.missing_skills or []),
        notes=application.notes,
        last_resume_id=application.last_resume_id,
        reminder_count=reminder_count,
        created_at=application.created_at,
        updated_at=application.updated_at,
    )

    return ApplicationMatchOut(application=app_out, match=MatchResultOut(**result.to_dict()))
