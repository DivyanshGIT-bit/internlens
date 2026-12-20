"""Health check endpoint reporting DB connectivity and active matcher provider."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Service and database health check")
async def health_check(db: Annotated[AsyncSession, Depends(get_db)]):
    """Verify API responsiveness, database reachability, and matcher configuration."""
    db_status = "ok"
    http_status = status.HTTP_200_OK
    overall = "ok"

    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover - verified when DB is unreachable
        db_status = f"error: {exc.__class__.__name__}"
        overall = "degraded"
        http_status = status.HTTP_503_SERVICE_UNAVAILABLE

    return JSONResponse(
        status_code=http_status,
        content={
            "status": overall,
            "service": settings.app_name,
            "database": db_status,
            "matcher_provider": settings.matcher_provider,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    )
