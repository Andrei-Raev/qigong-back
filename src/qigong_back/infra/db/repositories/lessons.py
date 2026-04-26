"""SQLAlchemy lesson repository."""

from uuid import UUID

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
        return [self._to_domain(model) for model in result.all()]

    async def get_lesson_by_id(self, lesson_id: UUID) -> Lesson | None:
        """Return a lesson by id if it exists."""
        model = await self._session.get(LessonModel, lesson_id)
        if model is None:
            return None
        return self._to_domain(model)

    @staticmethod
    def _to_domain(model: LessonModel) -> Lesson:
        """Map SQLAlchemy lesson model to domain entity."""
        return Lesson(
            id=model.id,
            title=model.title,
            description=model.description,
            order_index=model.order_index,
            video_object_key=model.video_object_key,
        )
