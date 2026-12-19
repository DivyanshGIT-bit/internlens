"""Optional shared-secret guard for internal worker trigger routes."""

import hmac
from typing import Annotated

from fastapi import Header, HTTPException, status

from app.core.config import settings


async def verify_worker_api_key(
    x_worker_key: Annotated[str | None, Header(alias="X-Worker-Key")] = None,
) -> None:
    """Validate `X-Worker-Key` header when `WORKER_API_KEY` is configured.

    When `WORKER_API_KEY` is empty (default for local development), requests
    are allowed through without a header.
    """
    expected = settings.worker_api_key.strip()
    if not expected:
        return

    if not x_worker_key or not hmac.compare_digest(x_worker_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Worker-Key header.",
        )
