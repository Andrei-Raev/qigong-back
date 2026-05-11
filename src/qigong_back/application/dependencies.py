"""Dependency wiring between presentation, domain and infrastructure."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.articles.services import ArticleService
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.infra.config import get_settings
from qigong_back.infra.db.repositories.articles import SqlAlchemyArticleRepository
from qigong_back.infra.db.repositories.courses import (
    SqlAlchemyCourseRepository,
    SqlAlchemyExerciseRepository,
)
from qigong_back.infra.db.session import get_db_session
from qigong_back.infra.storage import S3PresignedUrlClient


async def get_course_service() -> AsyncIterator[CourseService]:
    """Build a course service with infrastructure repository implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        course_repo = SqlAlchemyCourseRepository(session)
        exercise_repo = SqlAlchemyExerciseRepository(session)
        yield CourseService(
            course_repo=course_repo,
            exercise_repo=exercise_repo,
            video_signer=signer,
            image_signer=signer,
            video_url_expires_seconds=settings.storage.video_url_expires_seconds,
            image_url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_article_service() -> AsyncIterator[ArticleService]:
    """Build an article service with infrastructure repository implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        repo = SqlAlchemyArticleRepository(session)
        yield ArticleService(
            repo=repo,
            image_signer=signer,
            image_url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_session() -> AsyncIterator[AsyncSession]:
    """Expose DB session to presentation when low-level access is unavoidable."""
    async for session in get_db_session():
        yield session
