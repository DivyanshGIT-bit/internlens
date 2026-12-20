"""Notification dispatchers for reminders and deadline digests."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.models.reminder import Reminder, ReminderChannel

logger = logging.getLogger("internlens.notifier")


@dataclass(frozen=True, slots=True)
class NotificationResult:
    """Outcome of a single notification dispatch attempt."""

    ok: bool
    detail: str


async def _post_webhook(payload: dict[str, Any]) -> NotificationResult:
    url = (settings.webhook_url or "").strip()
    if not url:
        return NotificationResult(
            ok=False,
            detail="WEBHOOK_URL is not configured.",
        )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.warning("Webhook dispatch failed: %s", exc)
        return NotificationResult(ok=False, detail=f"Webhook request failed: {exc}")

    return NotificationResult(
        ok=True,
        detail=f"Webhook delivered (HTTP {response.status_code}).",
    )


async def dispatch_message(
    channel: ReminderChannel | str,
    title: str,
    body: str,
    metadata: dict[str, Any] | None = None,
) -> NotificationResult:
    """Dispatch a reminder or digest message via the selected channel."""
    resolved = ReminderChannel(channel) if isinstance(channel, str) else channel

    if resolved == ReminderChannel.IN_APP:
        logger.info("[IN-APP] %s — %s", title, body)
        return NotificationResult(ok=True, detail="Recorded for in-app notification feed.")

    if resolved == ReminderChannel.CONSOLE:
        logger.info("[CONSOLE] %s\n%s", title, body)
        return NotificationResult(ok=True, detail="Logged to console.")

    if resolved == ReminderChannel.WEBHOOK:
        text = f"**{title}**\n{body}"
        payload: dict[str, Any] = {
            "title": title,
            "message": body,
            "text": text,  # Slack-compatible
            "content": text,  # Discord-compatible
            "metadata": metadata or {},
        }
        return await _post_webhook(payload)

    if resolved == ReminderChannel.EMAIL:
        # Email/SMTP adapter stub for v1; wire aiosmtplib/provider here when needed.
        logger.warning("[EMAIL STUB] SMTP delivery not configured. Title=%r", title)
        return NotificationResult(
            ok=False,
            detail="Email channel stub: SMTP delivery is not configured yet.",
        )

    return NotificationResult(ok=False, detail=f"Unsupported channel: {resolved.value}")


async def dispatch_reminder(reminder: Reminder) -> NotificationResult:
    """Dispatch a single Reminder ORM record."""
    return await dispatch_message(
        channel=reminder.channel,
        title=f"InternLens Reminder ({reminder.application_id})",
        body=reminder.message,
        metadata={
            "reminder_id": str(reminder.id),
            "application_id": str(reminder.application_id),
            "remind_at": reminder.remind_at.isoformat(),
        },
    )
