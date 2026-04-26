"""Dependency wiring between presentation, domain and infrastructure."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.lessons.services import LessonService
from qigong_back.infra.db.repositories.lessons import SqlAlchemyLessonRepository
from qigong_back.infra.db.session import get_db_session


async def get_lesson_service() -> AsyncIterator[LessonService]:
    """Build a lesson service with an infrastructure repository implementation."""
    async for session in get_db_session():
        repository = SqlAlchemyLessonRepository(session)
        yield LessonService(repository)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Expose DB session to presentation when low-level access is unavoidable."""
    async for session in get_db_session():
        yield session
