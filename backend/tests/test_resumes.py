"""Tests for resume upload, parsing, listing, editing, re-parsing, and deletion."""

from __future__ import annotations

from uuid import uuid4

import httpx
import pytest


@pytest.mark.asyncio
async def test_upload_txt_and_pdf_resumes(
    client: httpx.AsyncClient, minimal_pdf_bytes: bytes
) -> None:
    txt_resp = await client.post(
        "/api/v1/resumes/upload",
        files={
            "file": (
                "sde_resume.txt",
                b"B.Tech CS. Skills: Python, FastAPI, ReactJS, Postgres, DSA, Docker, Git.",
                "text/plain",
            )
        },
        data={"title": "SDE Resume"},
    )
    assert txt_resp.status_code == 201, txt_resp.text
    txt_data = txt_resp.json()
    assert txt_data["title"] == "SDE Resume"
    assert txt_data["file_name"] == "sde_resume.txt"
    assert "fastapi" in txt_data["parsed_skills"]
    assert "react" in txt_data["parsed_skills"]
    assert "postgresql" in txt_data["parsed_skills"]
    assert "data structures & algorithms" in txt_data["parsed_skills"]

    pdf_resp = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("campus_cv.pdf", minimal_pdf_bytes, "application/pdf")},
    )
    assert pdf_resp.status_code == 201, pdf_resp.text
    pdf_data = pdf_resp.json()
    assert pdf_data["title"] == "campus cv"
    assert "python" in pdf_data["parsed_skills"]
    assert "postgresql" in pdf_data["parsed_skills"]


@pytest.mark.asyncio
async def test_upload_validation_guards(client: httpx.AsyncClient) -> None:
    bad_ext = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("script.exe", b"binary", "application/octet-stream")},
    )
    assert bad_ext.status_code == 415
    assert bad_ext.json()["error"]["code"] == "unsupported_media_type"

    empty = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("empty.md", b"   \n  ", "text/markdown")},
    )
    assert empty.status_code == 400
    assert empty.json()["error"]["code"] == "bad_request"


@pytest.mark.asyncio
async def test_list_get_update_reparse_and_delete_resume(client: httpx.AsyncClient) -> None:
    upload = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("backend.md", b"Python FastAPI SQL Docker", "text/markdown")},
        data={"title": "Backend v1"},
    )
    assert upload.status_code == 201
    resume_id = upload.json()["id"]

    listing = await client.get("/api/v1/resumes")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert "raw_text" not in listing.json()["items"][0]

    fetched = await client.get(f"/api/v1/resumes/{resume_id}")
    assert fetched.status_code == 200
    assert "Python FastAPI SQL Docker" in fetched.json()["raw_text"]

    # Manual skill override + rename
    updated = await client.patch(
        f"/api/v1/resumes/{resume_id}",
        json={"title": "Backend v2", "parsed_skills": ["Rust", "Postgres"]},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Backend v2"
    assert updated.json()["parsed_skills"] == ["postgresql", "rust"]

    # Re-parse restores canonical skills from raw_text
    reparsed = await client.patch(
        f"/api/v1/resumes/{resume_id}",
        json={"reparse": True},
    )
    assert reparsed.status_code == 200
    assert "fastapi" in reparsed.json()["parsed_skills"]
    assert "rust" not in reparsed.json()["parsed_skills"]

    deleted = await client.delete(f"/api/v1/resumes/{resume_id}")
    assert deleted.status_code == 204
    assert (await client.get(f"/api/v1/resumes/{resume_id}")).status_code == 404
    assert (await client.get(f"/api/v1/resumes/{uuid4()}")).status_code == 404
