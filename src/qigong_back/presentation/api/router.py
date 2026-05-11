"""Root API router."""

from fastapi import APIRouter

from qigong_back.presentation.api.v1.articles import router as articles_router
from qigong_back.presentation.api.v1.courses import router as courses_router
from qigong_back.presentation.api.v1.health import router as health_router
from qigong_back.presentation.api.v1.users import router as users_router

router = APIRouter()
router.include_router(health_router)
router.include_router(courses_router, prefix="/api/v1")
router.include_router(articles_router, prefix="/api/v1")
router.include_router(users_router, prefix="/api/v1")
