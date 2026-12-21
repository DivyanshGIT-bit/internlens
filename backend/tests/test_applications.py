"""Tests for application CRUD, /stats ordering, stage filtering, search, and cascade delete."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
import pytest


@pytest.mark.asyncio
async def test_health_endpoint(client: httpx.AsyncClient) -> None:
    resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["matcher_provider"] == "tfidf"


@pytest.mark.asyncio
async def test_applications_crud_stats_and_filters(client: httpx.AsyncClient) -> None:
    soon = (datetime.now(UTC) + timedelta(days=2)).isoformat()
    later = (datetime.now(UTC) + timedelta(days=20)).isoformat()

    a1 = await client.post(
        "/api/v1/applications",
        json={
            "company": "Acme Corp",
            "role": "Backend Intern",
            "location": "Bengaluru",
            "source_url": "https://careers.acme.example/backend",
            "stage": "applied",
            "deadline_at": soon,
            "job_description": "Python FastAPI Docker",
        },
    )
    assert a1.status_code == 201, a1.text
    a1_id = a1.json()["id"]

    a2 = await client.post(
        "/api/v1/applications",
        json={
            "company": "Nova AI",
            "role": "ML Intern",
            "location": "Remote",
            "stage": "oa",
            "deadline_at": later,
        },
    )
    assert a2.status_code == 201

    a3 = await client.post(
        "/api/v1/applications",
        json={"company": "Orbit Systems", "role": "Embedded Intern", "stage": "offer"},
    )
    assert a3.status_code == 201

    # Invalid URL rejected by Pydantic v2 validation
    bad_url = await client.post(
        "/api/v1/applications",
        json={"company": "Bad", "role": "Role", "source_url": "ftp://example.com/job"},
    )
    assert bad_url.status_code == 422
    assert bad_url.json()["error"]["code"] == "validation_error"

    # /stats must match before /{application_id}
    stats_resp = await client.get("/api/v1/applications/stats?due_within_days=7")
    assert stats_resp.status_code == 200, stats_resp.text
    stats = stats_resp.json()
    assert stats["total_applications"] == 3
    assert stats["active_applications"] == 2  # offer excluded from active
    assert stats["due_soon_count"] == 1
    assert stats["by_stage"]["applied"] == 1
    assert stats["by_stage"]["oa"] == 1
    assert stats["by_stage"]["offer"] == 1

    # Comma-separated & repeatable stage filtering + search
    filtered = await client.get("/api/v1/applications?stage=applied,oa&q=acme")
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["id"] == a1_id

    repeatable = await client.get("/api/v1/applications?stage=oa&stage=offer&sort_by=company&sort_order=asc")
    assert repeatable.status_code == 200
    assert [item["company"] for item in repeatable.json()["items"]] == [
        "Nova AI",
        "Orbit Systems",
    ]

    invalid_stage = await client.get("/api/v1/applications?stage=ghosted")
    assert invalid_stage.status_code == 400

    # Deadline & has_deadline filters
    due_soon = await client.get("/api/v1/applications?due_within_days=5")
    assert due_soon.status_code == 200 and due_soon.json()["total"] == 1
    no_deadline = await client.get("/api/v1/applications?has_deadline=false")
    assert no_deadline.status_code == 200 and no_deadline.json()["total"] == 1

    # Stage transition via PATCH
    patched = await client.patch(
        f"/api/v1/applications/{a1_id}",
        json={"stage": "interview", "notes": "Round 1 scheduled"},
    )
    assert patched.status_code == 200
    assert patched.json()["stage"] == "interview"
    assert patched.json()["notes"] == "Round 1 scheduled"


@pytest.mark.asyncio
async def test_delete_application_cascades_reminders(client: httpx.AsyncClient) -> None:
    app_resp = await client.post(
        "/api/v1/applications",
        json={"company": "Cascade Co", "role": "SWE Intern"},
    )
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    rem_resp = await client.post(
        "/api/v1/reminders",
        json={
            "application_id": app_id,
            "remind_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
            "channel": "in_app",
            "message": "Submit application",
        },
    )
    assert rem_resp.status_code == 201

    assert (await client.get(f"/api/v1/applications/{app_id}")).json()["reminder_count"] == 1

    del_resp = await client.delete(f"/api/v1/applications/{app_id}")
    assert del_resp.status_code == 204

    rem_list = await client.get(f"/api/v1/reminders?application_id={app_id}")
    assert rem_list.status_code == 200
    assert rem_list.json()["total"] == 0
