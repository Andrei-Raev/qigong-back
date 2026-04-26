"""Dependency wiring between presentation, domain and infrastructure."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.lessons.services import LessonService
from qigong_back.infra.config import get_settings
from qigong_back.infra.db.repositories.lessons import SqlAlchemyLessonRepository
from qigong_back.infra.db.session import get_db_session
from qigong_back.infra.storage import S3PresignedUrlClient


async def get_lesson_service() -> AsyncIterator[LessonService]:
    """Build a lesson service with an infrastructure repository implementation."""
    settings = get_settings()
    video_url_signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        repository = SqlAlchemyLessonRepository(session)
        yield LessonService(
            repository=repository,
            video_url_signer=video_url_signer,
            video_url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_session() -> AsyncIterator[AsyncSession]:
    """Expose DB session to presentation when low-level access is unavoidable."""
    async for session in get_db_session():
        yield session
