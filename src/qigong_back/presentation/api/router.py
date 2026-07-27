"""Root API router."""

from fastapi import APIRouter

from qigong_back.presentation.api.v1.admin import router as admin_router
from qigong_back.presentation.api.v1.articles import router as articles_router
from qigong_back.presentation.api.v1.auth import router as auth_router
from qigong_back.presentation.api.v1.bot import router as bot_router
from qigong_back.presentation.api.v1.content_blocks import router as content_blocks_router
from qigong_back.presentation.api.v1.course_tags import router as course_tags_router
from qigong_back.presentation.api.v1.courses import router as courses_router
from qigong_back.presentation.api.v1.documents import router as documents_router
from qigong_back.presentation.api.v1.exercises import router as exercises_router
from qigong_back.presentation.api.v1.health import router as health_router
from qigong_back.presentation.api.v1.media import router as media_router
from qigong_back.presentation.api.v1.payments import router as payments_router
from qigong_back.presentation.api.v1.subscriptions import router as subscriptions_router
from qigong_back.presentation.api.v1.users import router as users_router

router = APIRouter()
router.include_router(health_router)
router.include_router(courses_router, prefix="/api/v1")
router.include_router(exercises_router, prefix="/api/v1")
router.include_router(course_tags_router, prefix="/api/v1")
router.include_router(articles_router, prefix="/api/v1")
router.include_router(content_blocks_router, prefix="/api/v1")
router.include_router(documents_router, prefix="/api/v1")
router.include_router(media_router, prefix="/api/v1")
router.include_router(subscriptions_router, prefix="/api/v1")
router.include_router(users_router, prefix="/api/v1")
router.include_router(auth_router, prefix="/api/v1")
router.include_router(bot_router, prefix="/api/v1")
router.include_router(payments_router, prefix="/api/v1")
router.include_router(admin_router, prefix="/api/v1")
