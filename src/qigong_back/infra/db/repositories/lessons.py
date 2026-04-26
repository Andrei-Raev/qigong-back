"""SQLAlchemy lesson repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.lessons.entities import Lesson
from qigong_back.domain.features.lessons.repositories import LessonRepository
from qigong_back.infra.db.models.lesson import LessonModel


class SqlAlchemyLessonRepository(LessonRepository):
    """SQLAlchemy implementation of the lesson repository contract."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def list_lessons(self) -> list[Lesson]:
        """Return all lessons ordered by display index."""
        result = await self._session.scalars(
            select(LessonModel).order_by(LessonModel.order_index.asc()),
        )
        return [
            Lesson(
                id=model.id,
                title=model.title,
                description=model.description,
                order_index=model.order_index,
            )
            for model in result.all()
        ]
