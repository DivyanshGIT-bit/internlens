"""Async HTTP job functions invoked by the scheduler or --run-once CLI."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger("internlens.worker.jobs")

_PROCESS_DUE_PATH = "/api/v1/reminders/process-due"
_DIGEST_RUN_PATH = "/api/v1/digests/run"


async def _post_with_retry(
    path: str,
    payload: dict[str, Any],
    *,
    job_name: str,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any] | None:
    """POST to the backend with exponential backoff for transient network/5xx errors.

    Returns the parsed JSON body on success, or None if all attempts fail
    (or on non-retryable 4xx errors).
    """
    url = f"{settings.normalized_backend_url}{path}"
    headers = {"Content-Type": "application/json", **settings.auth_headers}
    owns_client = client is None
    http_client = client or httpx.AsyncClient(timeout=settings.request_timeout_seconds)

    try:
        for attempt in range(1, settings.max_retries + 1):
            try:
                response = await http_client.post(url, json=payload, headers=headers)
            except httpx.RequestError as exc:
                if attempt == settings.max_retries:
                    logger.error(
                        "job=%s status=failed reason=network_error attempt=%d/%d url=%s error=%s",
                        job_name,
                        attempt,
                        settings.max_retries,
                        url,
                        exc,
                    )
                    return None
                delay = settings.retry_backoff_seconds * (2 ** (attempt - 1))
                logger.warning(
                    "job=%s status=retrying reason=network_error attempt=%d/%d retry_in=%.1fs error=%s",
                    job_name,
                    attempt,
                    settings.max_retries,
                    delay,
                    exc,
                )
                await asyncio.sleep(delay)
                continue

            if response.is_success:
                data = response.json()
                logger.info(
                    "job=%s status=ok http=%d attempt=%d/%d url=%s",
                    job_name,
                    response.status_code,
                    attempt,
                    settings.max_retries,
                    url,
                )
                return data

            # Do not retry client errors (e.g., 401 bad X-Worker-Key, 422 payload error).
            if 400 <= response.status_code < 500:
                logger.error(
                    "job=%s status=failed reason=client_error http=%d url=%s body=%s",
                    job_name,
                    response.status_code,
                    url,
                    response.text[:300],
                )
                return None

            # Retry 5xx server errors with exponential backoff.
            if attempt == settings.max_retries:
                logger.error(
                    "job=%s status=failed reason=server_error http=%d attempt=%d/%d url=%s body=%s",
                    job_name,
                    response.status_code,
                    attempt,
                    settings.max_retries,
                    url,
                    response.text[:300],
                )
                return None

            delay = settings.retry_backoff_seconds * (2 ** (attempt - 1))
            logger.warning(
                "job=%s status=retrying reason=server_error http=%d attempt=%d/%d retry_in=%.1fs",
                job_name,
                response.status_code,
                attempt,
                settings.max_retries,
                delay,
            )
            await asyncio.sleep(delay)
    finally:
        if owns_client:
            await http_client.aclose()

    return None


async def process_due_reminders_job(
    *,
    dry_run: bool = False,
    limit: int = 100,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any] | None:
    """Trigger POST /api/v1/reminders/process-due on the backend."""
    result = await _post_with_retry(
        _PROCESS_DUE_PATH,
        {"dry_run": dry_run, "limit": limit},
        job_name="process_due_reminders",
        client=client,
    )
    if result is not None:
        logger.info(
            "job=process_due_reminders summary dry_run=%s found=%s sent=%s failed=%s",
            result.get("dry_run"),
            result.get("found"),
            result.get("sent"),
            result.get("failed"),
        )
    return result


async def daily_deadline_digest_job(
    *,
    dry_run: bool = False,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any] | None:
    """Trigger POST /api/v1/digests/run on the backend."""
    result = await _post_with_retry(
        _DIGEST_RUN_PATH,
        {
            "window_days": settings.digest_window_days,
            "channel": settings.digest_channel,
            "dry_run": dry_run,
        },
        job_name="daily_deadline_digest",
        client=client,
    )
    if result is not None:
        logger.info(
            "job=daily_deadline_digest summary channel=%s dry_run=%s dispatched=%s "
            "deadlines=%d pending_reminders=%d",
            result.get("channel"),
            result.get("dry_run"),
            result.get("dispatched"),
            len(result.get("upcoming_deadlines") or []),
            len(result.get("pending_reminders") or []),
        )
    return result
