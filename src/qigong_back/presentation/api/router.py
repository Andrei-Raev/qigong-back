"""Root API router."""

from fastapi import APIRouter

from qigong_back.presentation.api.v1.health import router as health_router
from qigong_back.presentation.api.v1.lessons import router as lessons_router

router = APIRouter()
router.include_router(health_router)
router.include_router(lessons_router, prefix="/api/v1")
