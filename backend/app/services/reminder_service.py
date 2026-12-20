"""Service layer for due-reminder processing and deadline digest generation."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application, ApplicationStage
from app.models.reminder import Reminder, ReminderChannel, ReminderStatus
from app.schemas.common import UpcomingDeadlineItem, ensure_utc
from app.schemas.reminder import (
    DigestOut,
    DigestRunOut,
    ProcessDueItemResult,
    ProcessDueOut,
    ReminderOut,
)
from app.services.notifier import dispatch_message, dispatch_reminder

_CLOSED_STAGES = (ApplicationStage.OFFER.value, ApplicationStage.REJECTED.value)


def utcnow() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


async def get_due_reminders(
    session: AsyncSession,
    *,
    now: datetime | None = None,
    limit: int = 100,
) -> list[Reminder]:
    """Fetch pending reminders whose remind_at timestamp is due."""
    reference = ensure_utc(now or utcnow())
    assert reference is not None
    stmt = (
        select(Reminder)
        .where(
            Reminder.status == ReminderStatus.PENDING.value,
            Reminder.remind_at <= reference,
        )
        .order_by(Reminder.remind_at.asc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def process_due_reminders(
    session: AsyncSession,
    *,
    dry_run: bool = False,
    limit: int = 100,
    now: datetime | None = None,
) -> ProcessDueOut:
    """Find due pending reminders, dispatch them, and persist delivery status."""
    checked_at = ensure_utc(now or utcnow())
    assert checked_at is not None

    due = await get_due_reminders(session, now=checked_at, limit=limit)
    results: list[ProcessDueItemResult] = []
    sent_count = 0
    failed_count = 0

    for reminder in due:
        if dry_run:
            results.append(
                ProcessDueItemResult(
                    reminder_id=reminder.id,
                    application_id=reminder.application_id,
                    channel=ReminderChannel(reminder.channel),
                    status=ReminderStatus.PENDING,
                    detail="Dry run — skipped dispatch.",
                )
            )
            continue

        outcome = await dispatch_reminder(reminder)
        if outcome.ok:
            reminder.status = ReminderStatus.SENT.value
            reminder.sent_at = checked_at
            sent_count += 1
        else:
            reminder.status = ReminderStatus.FAILED.value
            failed_count += 1

        results.append(
            ProcessDueItemResult(
                reminder_id=reminder.id,
                application_id=reminder.application_id,
                channel=ReminderChannel(reminder.channel),
                status=ReminderStatus(reminder.status),
                detail=outcome.detail,
            )
        )

    if due and not dry_run:
        await session.commit()

    return ProcessDueOut(
        checked_at=checked_at,
        dry_run=dry_run,
        found=len(due),
        sent=sent_count,
        failed=failed_count,
        results=results,
    )


async def build_upcoming_deadlines(
    session: AsyncSession,
    *,
    window_days: int = 7,
    now: datetime | None = None,
    limit: int = 50,
) -> list[UpcomingDeadlineItem]:
    """Return active applications with deadlines inside the next `window_days` days."""
    reference = ensure_utc(now or utcnow())
    assert reference is not None
    cutoff = reference + timedelta(days=window_days)

    stmt = (
        select(Application)
        .where(
            Application.deadline_at.is_not(None),
            Application.deadline_at >= reference,
            Application.deadline_at <= cutoff,
            Application.stage.not_in(_CLOSED_STAGES),
        )
        .order_by(Application.deadline_at.asc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).scalars().all()

    items: list[UpcomingDeadlineItem] = []
    for app in rows:
        deadline = ensure_utc(app.deadline_at)
        if deadline is None:
            continue
        delta_seconds = (deadline - reference).total_seconds()
        days_remaining = max(0, math.ceil(delta_seconds / 86400))
        items.append(
            UpcomingDeadlineItem(
                id=app.id,
                company=app.company,
                role=app.role,
                stage=app.stage,
                deadline_at=deadline,
                days_remaining=days_remaining,
                match_score=app.match_score,
            )
        )
    return items


def _format_digest_summary(
    window_days: int,
    deadlines: list[UpcomingDeadlineItem],
    reminders: list[ReminderOut],
) -> str:
    lines = [f"InternLens Digest — next {window_days} day(s):"]

    if deadlines:
        lines.append(f"\nUpcoming deadlines ({len(deadlines)}):")
        for item in deadlines:
            score_txt = f" | match {item.match_score:.0f}%" if item.match_score is not None else ""
            lines.append(
                f"- {item.company} — {item.role} [{item.stage}] "
                f"due in {item.days_remaining}d ({item.deadline_at.date().isoformat()}){score_txt}"
            )
    else:
        lines.append("\nUpcoming deadlines: none.")

    if reminders:
        lines.append(f"\nPending reminders ({len(reminders)}):")
        for rem in reminders:
            lines.append(f"- [{rem.channel.value}] {rem.remind_at.isoformat()}: {rem.message}")
    else:
        lines.append("\nPending reminders: none.")

    return "\n".join(lines)


async def build_digest(
    session: AsyncSession,
    *,
    window_days: int = 7,
    now: datetime | None = None,
) -> DigestOut:
    """Build a deadline & reminder digest payload without dispatching."""
    generated_at = ensure_utc(now or utcnow())
    assert generated_at is not None
    cutoff = generated_at + timedelta(days=window_days)

    deadlines = await build_upcoming_deadlines(session, window_days=window_days, now=generated_at)

    rem_stmt = (
        select(Reminder)
        .where(
            Reminder.status == ReminderStatus.PENDING.value,
            Reminder.remind_at <= cutoff,
        )
        .order_by(Reminder.remind_at.asc())
        .limit(100)
    )
    rem_rows = (await session.execute(rem_stmt)).scalars().all()
    pending_reminders = [ReminderOut.model_validate(row) for row in rem_rows]

    summary_text = _format_digest_summary(window_days, deadlines, pending_reminders)

    return DigestOut(
        generated_at=generated_at,
        window_days=window_days,
        upcoming_deadlines=deadlines,
        pending_reminders=pending_reminders,
        summary_text=summary_text,
    )


async def run_digest(
    session: AsyncSession,
    *,
    window_days: int = 7,
    channel: ReminderChannel = ReminderChannel.CONSOLE,
    dry_run: bool = False,
    now: datetime | None = None,
) -> DigestRunOut:
    """Generate and optionally dispatch a deadline digest."""
    digest = await build_digest(session, window_days=window_days, now=now)

    if dry_run:
        return DigestRunOut(
            **digest.model_dump(),
            channel=channel,
            dry_run=True,
            dispatched=False,
            dispatch_detail="Dry run — skipped dispatch.",
        )

    outcome = await dispatch_message(
        channel=channel,
        title=f"InternLens Digest ({window_days}d window)",
        body=digest.summary_text,
        metadata={
            "window_days": window_days,
            "deadline_count": len(digest.upcoming_deadlines),
            "pending_reminder_count": len(digest.pending_reminders),
        },
    )

    return DigestRunOut(
        **digest.model_dump(),
        channel=channel,
        dry_run=False,
        dispatched=outcome.ok,
        dispatch_detail=outcome.detail,
    )
