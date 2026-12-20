"""Aggregate v1 API router mounted under /api/v1."""

from fastapi import APIRouter

from app.api.v1.applications import router as applications_router
from app.api.v1.matching import router as matching_router
from app.api.v1.reminders import digests_router, reminders_router
from app.api.v1.resumes import router as resumes_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(resumes_router)
api_v1_router.include_router(applications_router)
api_v1_router.include_router(matching_router)
api_v1_router.include_router(reminders_router)
api_v1_router.include_router(digests_router)
