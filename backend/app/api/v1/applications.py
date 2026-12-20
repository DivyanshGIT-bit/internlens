"""Application CRUD, filtering, sorting, and dashboard stats endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.application import Application, ApplicationStage
from app.models.reminder import Reminder
from app.schemas.application import (
    ApplicationCreate,
    ApplicationOut,
    ApplicationStatsOut,
    ApplicationUpdate,
)
from app.schemas.common import Paginated
from app.services.reminder_service import build_upcoming_deadlines
from app.services.skill_extractor import normalize_skills

router = APIRouter(prefix="/applications", tags=["Applications"])

_CLOSED_STAGES = (ApplicationStage.OFFER.value, ApplicationStage.REJECTED.value)

SortField = Literal["updated_at", "deadline_at", "match_score", "company"]
SortOrder = Literal["asc", "desc"]


def _parse_stages(raw_stages: list[str] | None) -> list[str]:
    if not raw_stages:
        return []
    valid = {stage.value for stage in ApplicationStage}
    parsed: list[str] = []
    for entry in raw_stages:
        for part in entry.split(","):
            token = part.strip().lower()
            if not token:
                continue
            if token not in valid:
                allowed = ", ".join(sorted(valid))
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid stage filter '{token}'. Allowed values: {allowed}.",
                )
            parsed.append(token)
    return sorted(set(parsed))


def _serialize_application(app: Application, reminder_count: int = 0) -> ApplicationOut:
    return ApplicationOut(
        id=app.id,
        company=app.company,
        role=app.role,
        location=app.location,
        source_url=app.source_url,
        stage=ApplicationStage(app.stage),
        deadline_at=app.deadline_at,
        job_description=app.job_description,
        match_score=app.match_score,
        missing_skills=list(app.missing_skills or []),
        notes=app.notes,
        last_resume_id=app.last_resume_id,
        reminder_count=reminder_count,
        created_at=app.created_at,
        updated_at=app.updated_at,
    )


async def _get_reminder_counts(
    db: AsyncSession, application_ids: list[UUID]
) -> dict[UUID, int]:
    if not application_ids:
        return {}
    stmt = (
        select(Reminder.application_id, func.count(Reminder.id))
        .where(Reminder.application_id.in_(application_ids))
        .group_by(Reminder.application_id)
    )
    rows = (await db.execute(stmt)).all()
    return {app_id: int(count) for app_id, count in rows}


@router.post(
    "",
    response_model=ApplicationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new tracked application",
)
async def create_application(
    payload: ApplicationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplicationOut:
    """Create a new internship or job application record."""
    application = Application(
        company=payload.company,
        role=payload.role,
        location=payload.location,
        source_url=payload.source_url,
        stage=payload.stage.value,
        deadline_at=payload.deadline_at,
        job_description=payload.job_description,
        notes=payload.notes,
        missing_skills=[],
    )
    db.add(application)
    await db.commit()
    await db.refresh(application)
    return _serialize_application(application, reminder_count=0)


@router.get(
    "",
    response_model=Paginated[ApplicationOut],
    summary="List applications with filtering, search, sorting, and pagination",
)
async def list_applications(
    db: Annotated[AsyncSession, Depends(get_db)],
    stage: list[str] | None = Query(
        default=None,
        description="Stage filter (repeatable or comma-separated): saved, applied, oa, interview, offer, rejected",
    ),
    q: str | None = Query(default=None, description="Search company, role, or location"),
    has_deadline: bool | None = Query(default=None),
    due_within_days: int | None = Query(default=None, ge=1, le=365),
    min_score: float | None = Query(default=None, ge=0.0, le=100.0),
    sort_by: SortField = Query(default="updated_at"),
    sort_order: SortOrder = Query(default="desc"),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Paginated[ApplicationOut]:
    """Query tracked applications with optional stage, search, deadline, and score filters."""
    conditions = []

    parsed_stages = _parse_stages(stage)
    if parsed_stages:
        conditions.append(Application.stage.in_(parsed_stages))

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        conditions.append(
            or_(
                Application.company.ilike(pattern),
                Application.role.ilike(pattern),
                Application.location.ilike(pattern),
            )
        )

    if has_deadline is True:
        conditions.append(Application.deadline_at.is_not(None))
    elif has_deadline is False:
        conditions.append(Application.deadline_at.is_(None))

    if due_within_days is not None:
        now = datetime.now(UTC)
        cutoff = now + timedelta(days=due_within_days)
        conditions.append(Application.deadline_at.is_not(None))
        conditions.append(Application.deadline_at >= now)
        conditions.append(Application.deadline_at <= cutoff)

    if min_score is not None:
        conditions.append(Application.match_score.is_not(None))
        conditions.append(Application.match_score >= min_score)

    count_stmt = select(func.count(Application.id))
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    sort_column = {
        "updated_at": Application.updated_at,
        "deadline_at": Application.deadline_at,
        "match_score": Application.match_score,
        "company": Application.company,
    }[sort_by]
    order_clause = (
        sort_column.asc().nulls_last()
        if sort_order == "asc"
        else sort_column.desc().nulls_last()
    )

    stmt = select(Application)
    if conditions:
        stmt = stmt.where(*conditions)
    stmt = stmt.order_by(order_clause, Application.updated_at.desc()).limit(limit).offset(offset)

    rows = list((await db.execute(stmt)).scalars().all())
    reminder_counts = await _get_reminder_counts(db, [row.id for row in rows])

    return Paginated[ApplicationOut](
        items=[_serialize_application(row, reminder_counts.get(row.id, 0)) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


# NOTE: Must stay registered BEFORE /{application_id} so "stats" is not parsed as a UUID.
@router.get(
    "/stats",
    response_model=ApplicationStatsOut,
    summary="Dashboard statistics across tracked applications",
)
async def get_application_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    due_within_days: int = Query(default=7, ge=1, le=90),
) -> ApplicationStatsOut:
    """Return stage counts, average match score, and upcoming deadlines."""
    by_stage = {stage.value: 0 for stage in ApplicationStage}
    stage_stmt = select(Application.stage, func.count(Application.id)).group_by(Application.stage)
    for stage_value, count in (await db.execute(stage_stmt)).all():
        by_stage[stage_value] = int(count)

    total = sum(by_stage.values())
    active = sum(count for stage_value, count in by_stage.items() if stage_value not in _CLOSED_STAGES)

    avg_score_raw = (
        await db.execute(
            select(func.avg(Application.match_score)).where(Application.match_score.is_not(None))
        )
    ).scalar_one_or_none()
    avg_score = round(float(avg_score_raw), 2) if avg_score_raw is not None else None

    upcoming = await build_upcoming_deadlines(db, window_days=due_within_days, limit=10)

    return ApplicationStatsOut(
        total_applications=total,
        active_applications=active,
        by_stage=by_stage,
        average_match_score=avg_score,
        due_soon_count=len(upcoming),
        due_within_days=due_within_days,
        upcoming_deadlines=upcoming,
    )


@router.get(
    "/{application_id}",
    response_model=ApplicationOut,
    summary="Get a single application",
)
async def get_application(
    application_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplicationOut:
    """Fetch a tracked application along with its reminder count."""
    application = await db.get(Application, application_id)
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found."
        )
    counts = await _get_reminder_counts(db, [application.id])
    return _serialize_application(application, counts.get(application.id, 0))


@router.patch(
    "/{application_id}",
    response_model=ApplicationOut,
    summary="Partially update an application or transition its stage",
)
async def update_application(
    application_id: UUID,
    payload: ApplicationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplicationOut:
    """Update any subset of application fields including pipeline stage."""
    application = await db.get(Application, application_id)
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found."
        )

    updates = payload.model_dump(exclude_unset=True)
    if "stage" in updates and updates["stage"] is not None:
        updates["stage"] = updates["stage"].value
    if "missing_skills" in updates and updates["missing_skills"] is not None:
        updates["missing_skills"] = normalize_skills(updates["missing_skills"])

    for field, value in updates.items():
        setattr(application, field, value)

    application.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(application)

    counts = await _get_reminder_counts(db, [application.id])
    return _serialize_application(application, counts.get(application.id, 0))


@router.delete(
    "/{application_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an application and its reminders",
)
async def delete_application(
    application_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    """Delete an application; associated reminders cascade-delete automatically."""
    application = await db.get(Application, application_id)
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found."
        )
    await db.delete(application)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
