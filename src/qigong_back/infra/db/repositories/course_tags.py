"""SQLAlchemy course tag repository (read-only over Directus)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.course_tags.entities import CourseTag
from qigong_back.domain.features.course_tags.repositories import CourseTagRepository
from qigong_back.infra.db.models.course_tag import CourseTagModel


class SqlAlchemyCourseTagRepository(CourseTagRepository):
    """SQLAlchemy implementation of the course tag repository contract."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def list_tags(self) -> list[CourseTag]:
        """Return all tags ordered by display index."""
        result = await self._session.scalars(
            select(CourseTagModel).order_by(CourseTagModel.order_index.asc()),
        )
        return [self._to_domain(model) for model in result.all()]

    async def get_by_id(self, tag_id: str) -> CourseTag | None:
        """Return a tag by id if it exists."""
        model = await self._session.get(CourseTagModel, tag_id)
        if model is None:
            return None
        return self._to_domain(model)

    @staticmethod
    def _to_domain(model: CourseTagModel) -> CourseTag:
        """Map SQLAlchemy course tag model to domain entity."""
        return CourseTag(id=model.id, label=model.label, order_index=model.order_index)
