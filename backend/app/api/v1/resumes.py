"""Resume upload, parsing, listing, editing, and deletion endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.resume import Resume
from app.schemas.common import Paginated
from app.schemas.resume import ResumeOut, ResumeSummary, ResumeUpdate
from app.services.pdf_extractor import (
    EmptyResumeTextError,
    FileTooLargeError,
    ResumeExtractionError,
    UnsupportedFileTypeError,
    extract_resume_text,
)
from app.services.skill_extractor import extract_skills, normalize_skills

router = APIRouter(prefix="/resumes", tags=["Resumes"])


def _default_title(file_name: str) -> str:
    stem = Path(file_name).stem.replace("_", " ").replace("-", " ").strip()
    return (stem or "Untitled Resume")[:160]


@router.post(
    "/upload",
    response_model=ResumeOut,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and parse a resume (.pdf, .txt, .md)",
)
async def upload_resume(
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
) -> ResumeOut:
    """Extract text from an uploaded resume, parse B.Tech. skills, and store it."""
    content = await file.read()
    raw_filename = file.filename or ""

    try:
        extracted = extract_resume_text(
            content=content,
            file_name=raw_filename,
            content_type=file.content_type,
        )
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)) from exc
    except FileTooLargeError as exc:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)) from exc
    except (EmptyResumeTextError, ResumeExtractionError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    resolved_title = (title or "").strip()[:160] or _default_title(extracted.file_name)
    parsed_skills = extract_skills(extracted.text)

    resume = Resume(
        title=resolved_title,
        file_name=extracted.file_name,
        raw_text=extracted.text,
        parsed_skills=parsed_skills,
    )
    db.add(resume)
    await db.commit()
    await db.refresh(resume)
    return ResumeOut.model_validate(resume)


@router.get("", response_model=Paginated[ResumeSummary], summary="List uploaded resumes")
async def list_resumes(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Paginated[ResumeSummary]:
    """List resumes ordered newest-first without returning bulky raw_text."""
    total = (await db.execute(select(func.count(Resume.id)))).scalar_one()
    stmt = (
        select(Resume)
        .order_by(Resume.uploaded_at.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return Paginated[ResumeSummary](
        items=[ResumeSummary.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{resume_id}", response_model=ResumeOut, summary="Get a single resume")
async def get_resume(
    resume_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ResumeOut:
    """Fetch a resume including extracted raw_text and parsed_skills."""
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return ResumeOut.model_validate(resume)


@router.patch("/{resume_id}", response_model=ResumeOut, summary="Update or re-parse a resume")
async def update_resume(
    resume_id: UUID,
    payload: ResumeUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ResumeOut:
    """Rename a resume, manually adjust parsed skills, or re-run skill extraction."""
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    if payload.title is not None:
        resume.title = payload.title

    if payload.parsed_skills is not None:
        resume.parsed_skills = normalize_skills(payload.parsed_skills)
    elif payload.reparse:
        resume.parsed_skills = extract_skills(resume.raw_text)

    await db.commit()
    await db.refresh(resume)
    return ResumeOut.model_validate(resume)


@router.delete(
    "/{resume_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a resume",
)
async def delete_resume(
    resume_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    """Delete a resume; referencing applications keep their scores with last_resume_id=NULL."""
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    await db.delete(resume)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
