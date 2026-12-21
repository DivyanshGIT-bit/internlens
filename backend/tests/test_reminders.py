"""Tests for reminder CRUD, due processing, worker key guard, and digest routes."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app.core.config import settings


@pytest.mark.asyncio
async def test_reminders_crud_and_process_due(client: httpx.AsyncClient) -> None:
    app_resp = await client.post(
        "/api/v1/applications",
        json={
            "company": "CloudX",
            "role": "SWE Intern",
            "stage": "applied",
            "deadline_at": (datetime.now(UTC) + timedelta(days=3)).isoformat(),
        },
    )
    app_id = app_resp.json()["id"]
    past_due = (datetime.now(UTC) - timedelta(minutes=10)).isoformat()

    r_console = await client.post(
        "/api/v1/reminders",
        json={
            "application_id": app_id,
            "remind_at": past_due,
            "channel": "console",
            "message": "Complete OA",
        },
    )
    assert r_console.status_code == 201
    r_console_id = r_console.json()["id"]

    r_email = await client.post(
        "/api/v1/reminders",
        json={
            "application_id": app_id,
            "remind_at": past_due,
            "channel": "email",
            "message": "Email stub reminder",
        },
    )
    assert r_email.status_code == 201

    r_future = await client.post(
        "/api/v1/reminders",
        json={
            "application_id": app_id,
            "remind_at": (datetime.now(UTC) + timedelta(days=10)).isoformat(),
            "channel": "in_app",
            "message": "Future follow-up",
        },
    )
    assert r_future.status_code == 201
    r_future_id = r_future.json()["id"]

    # Cancel future reminder via PATCH
    cancelled = await client.patch(
        f"/api/v1/reminders/{r_future_id}",
        json={"status": "cancelled"},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    # List filtered by status
    pending = await client.get("/api/v1/reminders?status=pending")
    assert pending.status_code == 200
    assert pending.json()["total"] == 2

    # Dry run does not mutate status
    dry = await client.post("/api/v1/reminders/process-due", json={"dry_run": True})
    assert dry.status_code == 200
    assert dry.json()["found"] == 2
    assert dry.json()["sent"] == 0
    assert (await client.get(f"/api/v1/reminders/{r_console_id}")).json()["status"] == "pending"

    # Real run sends console reminder and marks unconfigured email stub as failed
    real = await client.post("/api/v1/reminders/process-due", json={"dry_run": False})
    assert real.status_code == 200
    assert real.json()["found"] == 2
    assert real.json()["sent"] == 1
    assert real.json()["failed"] == 1

    sent_rec = (await client.get(f"/api/v1/reminders/{r_console_id}")).json()
    assert sent_rec["status"] == "sent"
    assert sent_rec["sent_at"] is not None

    # Delete cancelled reminder
    assert (await client.delete(f"/api/v1/reminders/{r_future_id}")).status_code == 204
    assert (await client.get(f"/api/v1/reminders/{r_future_id}")).status_code == 404


@pytest.mark.asyncio
async def test_digests_and_worker_api_key_guard(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    soon = (datetime.now(UTC) + timedelta(days=2)).isoformat()
    active_app = await client.post(
        "/api/v1/applications",
        json={"company": "Active Co", "role": "Intern", "stage": "oa", "deadline_at": soon},
    )
    active_id = active_app.json()["id"]

    # Closed stage should NOT show up in upcoming deadlines digest
    await client.post(
        "/api/v1/applications",
        json={"company": "Closed Co", "role": "Intern", "stage": "rejected", "deadline_at": soon},
    )

    await client.post(
        "/api/v1/reminders",
        json={
            "application_id": active_id,
            "remind_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
            "channel": "in_app",
            "message": "Prep DP problems",
        },
    )

    preview = await client.get("/api/v1/digests/preview?window_days=7")
    assert preview.status_code == 200
    dig = preview.json()
    assert [d["company"] for d in dig["upcoming_deadlines"]] == ["Active Co"]
    assert len(dig["pending_reminders"]) == 1
    assert "Active Co" in dig["summary_text"]

    # Enforce X-Worker-Key on trigger routes
    monkeypatch.setattr(settings, "worker_api_key", "ci-secret-token")

    assert (await client.post("/api/v1/reminders/process-due", json={})).status_code == 401
    assert (await client.post("/api/v1/digests/run", json={})).status_code == 401

    headers = {"X-Worker-Key": "ci-secret-token"}
    dry_run = await client.post(
        "/api/v1/digests/run",
        json={"window_days": 7, "channel": "console", "dry_run": True},
        headers=headers,
    )
    assert dry_run.status_code == 200
    assert dry_run.json()["dispatched"] is False

    real_run = await client.post(
        "/api/v1/digests/run",
        json={"window_days": 7, "channel": "console", "dry_run": False},
        headers=headers,
    )
    assert real_run.status_code == 200
    assert real_run.json()["dispatched"] is True
