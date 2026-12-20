"""APScheduler entrypoint for InternLens background jobs.

Usage:
    python -m app.scheduler
    python -m app.scheduler --run-once
    python -m app.scheduler --run-once --dry-run
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import signal
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.config import settings
from app.jobs import daily_deadline_digest_job, process_due_reminders_job

logger = logging.getLogger("internlens.worker.scheduler")


def _configure_logging() -> None:
    level_name = settings.log_level.upper().strip()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def _resolve_timezone(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise RuntimeError(
            f"Timezone {tz_name!r} was not found. "
            "On Windows, install 'tzdata' (pip install tzdata) or use 'UTC'."
        ) from exc


def build_scheduler() -> AsyncIOScheduler:
    """Create and register reminder polling and daily digest jobs."""
    tz = _resolve_timezone(settings.digest_timezone)
    scheduler = AsyncIOScheduler(timezone=tz)

    scheduler.add_job(
        process_due_reminders_job,
        trigger=IntervalTrigger(seconds=settings.reminder_poll_seconds, timezone=tz),
        id="process_due_reminders",
        name="Poll and dispatch due reminders",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=30,
    )

    scheduler.add_job(
        daily_deadline_digest_job,
        trigger=CronTrigger.from_crontab(settings.digest_cron, timezone=tz),
        id="daily_deadline_digest",
        name="Daily upcoming deadline digest",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )

    return scheduler


async def run_once(*, dry_run: bool = False) -> int:
    """Execute both jobs once sequentially (for smoke testing or external cron)."""
    logger.info(
        "Running one-shot worker check backend=%s dry_run=%s window_days=%d channel=%s",
        settings.normalized_backend_url,
        dry_run,
        settings.digest_window_days,
        settings.digest_channel,
    )
    reminders_result = await process_due_reminders_job(dry_run=dry_run)
    digest_result = await daily_deadline_digest_job(dry_run=dry_run)

    if reminders_result is None or digest_result is None:
        logger.error(
            "One-shot check completed with errors (reminders_ok=%s digest_ok=%s).",
            reminders_result is not None,
            digest_result is not None,
        )
        return 1

    logger.info("One-shot check completed successfully.")
    return 0


async def run_scheduler() -> None:
    """Start AsyncIOScheduler and block until SIGINT or SIGTERM."""
    scheduler = build_scheduler()
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    def _request_shutdown(sig_name: str) -> None:
        logger.info("Received %s; shutting down scheduler gracefully...", sig_name)
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _request_shutdown, sig.name)
        except NotImplementedError:
            # Windows ProactorEventLoop fallback
            signal.signal(sig, lambda s, _frame: loop.call_soon_threadsafe(
                _request_shutdown, signal.Signals(s).name
            ))

    scheduler.start()
    logger.info(
        "InternLens worker started backend=%s poll=%ss cron=%r tz=%s window=%dd channel=%s",
        settings.normalized_backend_url,
        settings.reminder_poll_seconds,
        settings.digest_cron,
        settings.digest_timezone,
        settings.digest_window_days,
        settings.digest_channel,
    )
    for job in scheduler.get_jobs():
        logger.info("Scheduled job id=%s next_run=%s", job.id, job.next_run_time)

    try:
        await stop_event.wait()
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)
        logger.info("InternLens worker stopped cleanly.")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="InternLens APScheduler worker")
    parser.add_argument(
        "--run-once",
        action="store_true",
        help="Run reminder polling and digest jobs once and exit.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Pass dry_run=true when using --run-once (skips dispatch/DB mutations).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    _configure_logging()
    args = parse_args(argv)

    try:
        if args.run_once:
            return asyncio.run(run_once(dry_run=args.dry_run))
        asyncio.run(run_scheduler())
        return 0
    except KeyboardInterrupt:
        logger.info("Interrupted by user; exiting.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
