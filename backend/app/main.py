"""FastAPI application entrypoint for InternLens."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.router import api_v1_router
from app.api.v1.health import router as health_router
from app.core.config import settings
from app.core.database import engine
from app.schemas.common import ErrorDetail, ErrorResponse

logger = logging.getLogger("internlens.app")

OPENAPI_TAGS = [
    {"name": "Health", "description": "Service status, DB connectivity, and matcher config."},
    {"name": "Resumes", "description": "Upload, parse, inspect, edit, and delete student resumes."},
    {
        "name": "Applications",
        "description": "CRUD, stage pipeline transitions, filtering, and dashboard stats.",
    },
    {
        "name": "Matching",
        "description": "Stateless preview and persisted resume-vs-JD match scoring.",
    },
    {"name": "Reminders", "description": "Schedule, manage, and dispatch due reminders."},
    {"name": "Digests", "description": "Preview and trigger upcoming deadline digests."},
]

_STATUS_CODE_LABELS = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    409: "conflict",
    413: "payload_too_large",
    415: "unsupported_media_type",
    422: "validation_error",
    500: "internal_error",
    501: "not_implemented",
    502: "bad_gateway",
}


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details=None,
) -> JSONResponse:
    body = ErrorResponse(error=ErrorDetail(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=body.model_dump())


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Check database connectivity on startup and dispose engine cleanly on shutdown."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Database connectivity check succeeded (%s).", "sqlite" if settings.is_sqlite else "postgresql")
    except Exception as exc:  # pragma: no cover - startup warning only
        logger.warning("Database connectivity check failed on startup: %s", exc)

    yield

    await engine.dispose()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Automated Internship & Job Application Tracker with a Resume Matcher "
            "for B.Tech. students."
        ),
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        code = _STATUS_CODE_LABELS.get(exc.status_code, f"http_{exc.status_code}")
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        details = None if isinstance(exc.detail, str) else exc.detail
        return _error_response(exc.status_code, code, message, details)

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Ensure error details are JSON-serializable
        clean_errors = [
            {
                "loc": list(err.get("loc", ())),
                "msg": err.get("msg", "Invalid value"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "validation_error",
            "Request validation failed.",
            clean_errors,
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "internal_error",
            "An unexpected internal error occurred.",
        )

    application.include_router(health_router)
    application.include_router(api_v1_router)

    return application


app = create_app()
