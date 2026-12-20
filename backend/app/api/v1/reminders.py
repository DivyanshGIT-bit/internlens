"""Reminder CRUD, due-reminder dispatch, and deadline digest endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import verify_worker_api_key
from app.models.application import Application
from app.models.reminder import Reminder, ReminderChannel, ReminderStatus
from app.schemas.common import Paginated
from app.schemas.reminder import (
    DigestOut,
    DigestRequest,
    DigestRunOut,
    ProcessDueOut,
    ProcessDueRequest,
    ReminderCreate,
    ReminderOut,
    ReminderUpdate,
)
from app.services.reminder_service import build_digest, process_due_reminders, run_digest

reminders_router = APIRouter(prefix="/reminders", tags=["Reminders"])
digests_router = APIRouter(prefix="/digests", tags=["Digests"])


@reminders_router.post(
    "",
    response_model=ReminderOut,
    status_code=status.HTTP_201_CREATED,
    summary="Schedule a new application reminder",
)
async def create_reminder(
    payload: ReminderCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReminderOut:
    """Create a reminder attached to an existing application."""
    application = await db.get(Application, payload.application_id)
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found."
        )

    reminder = Reminder(
        application_id=payload.application_id,
        remind_at=payload.remind_at,
        channel=payload.channel.value,
        status=ReminderStatus.PENDING.value,
        message=payload.message,
    )
    db.add(reminder)
    await db.commit()
    await db.refresh(reminder)
    return ReminderOut.model_validate(reminder)


@reminders_router.get(
    "",
    response_model=Paginated[ReminderOut],
    summary="List reminders ordered by remind_at ascending",
)
async def list_reminders(
    db: Annotated[AsyncSession, Depends(get_db)],
    application_id: UUID | None = Query(default=None),
    status_filter: ReminderStatus | None = Query(default=None, alias="status"),
    channel: ReminderChannel | None = Query(default=None),
    due_before: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> Paginated[ReminderOut]:
    """Filter reminders by application, status, channel, or cutoff timestamp."""
    conditions = []
    if application_id is not None:
        conditions.append(Reminder.application_id == application_id)
    if status_filter is not None:
        conditions.append(Reminder.status == status_filter.value)
    if channel is not None:
        conditions.append(Reminder.channel == channel.value)
    if due_before is not None:
        conditions.append(Reminder.remind_at <= due_before)

    count_stmt = select(func.count(Reminder.id))
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    stmt = select(Reminder)
    if conditions:
        stmt = stmt.where(*conditions)
    stmt = stmt.order_by(Reminder.remind_at.asc()).limit(limit).offset(offset)

    rows = (await db.execute(stmt)).scalars().all()
    return Paginated[ReminderOut](
        items=[ReminderOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


# NOTE: Keep /process-due registered BEFORE /{reminder_id}.
@reminders_router.post(
    "/process-due",
    response_model=ProcessDueOut,
    dependencies=[Depends(verify_worker_api_key)],
    summary="Dispatch all due pending reminders",
)
async def trigger_process_due(
    db: Annotated[AsyncSession, Depends(get_db)],
    payload: ProcessDueRequest = Body(default_factory=ProcessDueRequest),
) -> ProcessDueOut:
    """Process due reminders (invoked by APScheduler worker or manually)."""
    return await process_due_reminders(db, dry_run=payload.dry_run, limit=payload.limit)


@reminders_router.get(
    "/{reminder_id}",
    response_model=ReminderOut,
    summary="Get a single reminder",
)
async def get_reminder(
    reminder_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReminderOut:
    """Fetch a single reminder by ID."""
    reminder = await db.get(Reminder, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    return ReminderOut.model_validate(reminder)


@reminders_router.patch(
    "/{reminder_id}",
    response_model=ReminderOut,
    summary="Update, reschedule, or cancel a reminder",
)
async def update_reminder(
    reminder_id: UUID,
    payload: ReminderUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReminderOut:
    """Update reminder schedule, channel, message, or status."""
    reminder = await db.get(Reminder, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "channel" in updates and updates["channel"] is not None:
        updates["channel"] = updates["channel"].value
    if "status" in updates and updates["status"] is not None:
        updates["status"] = updates["status"].value

    for field, value in updates.items():
        setattr(reminder, field, value)

    await db.commit()
    await db.refresh(reminder)
    return ReminderOut.model_validate(reminder)


@reminders_router.delete(
    "/{reminder_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a reminder",
)
async def delete_reminder(
    reminder_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    """Delete a scheduled reminder."""
    reminder = await db.get(Reminder, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    await db.delete(reminder)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@digests_router.get(
    "/preview",
    response_model=DigestOut,
    summary="Preview the upcoming deadlines and reminders digest",
)
async def preview_digest(
    db: Annotated[AsyncSession, Depends(get_db)],
    window_days: int = Query(default=settings.digest_window_days, ge=1, le=90),
) -> DigestOut:
    """Generate a deadline digest preview without dispatching it."""
    return await build_digest(db, window_days=window_days)


@digests_router.post(
    "/run",
    response_model=DigestRunOut,
    dependencies=[Depends(verify_worker_api_key)],
    summary="Generate and dispatch a deadline digest",
)
async def trigger_digest_run(
    db: Annotated[AsyncSession, Depends(get_db)],
    payload: DigestRequest = Body(default_factory=DigestRequest),
) -> DigestRunOut:
    """Trigger digest generation and notification (invoked by worker or UI)."""
    return await run_digest(
        db,
        window_days=payload.window_days,
        channel=payload.channel,
        dry_run=payload.dry_run,
    )
