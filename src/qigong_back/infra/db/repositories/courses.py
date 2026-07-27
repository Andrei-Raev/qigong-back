"""SQLAlchemy course and exercise repositories (read-only over Directus).

Content is owned by Directus in schema ``cms``; these repositories only read it.
A file reference (UUID) on a row is resolved to its object key via
``DirectusFileKeyResolver``. The single write retained is the bot's
``telegram_file_id`` cache on an exercise.
"""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.course_tags.entities import CourseTag
from qigong_back.domain.features.courses.entities import Course, Exercise
from qigong_back.domain.features.courses.repositories import (
    CourseRepository,
    ExerciseRepository,
)
from qigong_back.infra.db.models.course import CourseModel
from qigong_back.infra.db.models.course_tag import CourseTagModel
from qigong_back.infra.db.models.exercise import ExerciseModel
from qigong_back.infra.db.repositories.cms_files import DirectusFileKeyResolver


class SqlAlchemyCourseRepository(CourseRepository):
    """SQLAlchemy implementation of the course repository contract."""

    def __init__(self, session: AsyncSession, file_resolver: DirectusFileKeyResolver) -> None:
        """Initialize repository with a session and a file-key resolver."""
        self._session = session
        self._files = file_resolver

    async def list_courses(self) -> list[Course]:
        """Return all courses ordered by tag index, course index, then title."""
        exercise_count = func.count(ExerciseModel.id).label("exercise_count")
        stmt = (
            select(CourseModel, CourseTagModel, exercise_count)
            .join(CourseTagModel, CourseModel.tag == CourseTagModel.id)
            .outerjoin(ExerciseModel, ExerciseModel.course == CourseModel.id)
            .group_by(CourseModel.id, CourseTagModel.id)
            .order_by(
                CourseTagModel.order_index.asc(),
                CourseModel.order_index.asc(),
                CourseModel.title.asc(),
            )
        )
        result = await self._session.execute(stmt)
        return [
            await self._to_domain(course_model, count, tag_model=tag_model)
            for course_model, tag_model, count in result.all()
        ]

    async def get_course_by_id(self, course_id: UUID) -> Course | None:
        """Return a course by id if it exists."""
        exercise_count = func.count(ExerciseModel.id).label("exercise_count")
        stmt = (
            select(CourseModel, CourseTagModel, exercise_count)
            .join(CourseTagModel, CourseModel.tag == CourseTagModel.id)
            .outerjoin(ExerciseModel, ExerciseModel.course == CourseModel.id)
            .where(CourseModel.id == course_id)
            .group_by(CourseModel.id, CourseTagModel.id)
        )
        row = (await self._session.execute(stmt)).one_or_none()
        if row is None:
            return None
        course_model, tag_model, count = row
        return await self._to_domain(course_model, count, tag_model=tag_model)

    async def _to_domain(
        self,
        model: CourseModel,
        exercise_count: int,
        *,
        tag_model: CourseTagModel | None = None,
    ) -> Course:
        """Map SQLAlchemy course model to domain entity, resolving its preview."""
        if tag_model is None:
            msg = f"Course {model.id} is missing tag data"
            raise ValueError(msg)
        tag_entity = CourseTag(
            id=tag_model.id,
            label=tag_model.label,
            order_index=tag_model.order_index,
        )
        return Course(
            id=model.id,
            title=model.title,
            description=model.description,
            for_whom=model.for_whom,
            how_to_practice=model.how_to_practice,
            is_free=model.is_free,
            preview_image_key=await self._files.resolve(model.preview_image),
            exercise_count=exercise_count,
            tag=tag_entity,
            order_index=model.order_index,
        )


class SqlAlchemyExerciseRepository(ExerciseRepository):
    """SQLAlchemy implementation of the exercise repository contract."""

    def __init__(self, session: AsyncSession, file_resolver: DirectusFileKeyResolver) -> None:
        """Initialize repository with a session and a file-key resolver."""
        self._session = session
        self._files = file_resolver

    async def list_exercises_by_course(self, course_id: UUID) -> list[Exercise]:
        """Return exercises belonging to a course ordered by display index."""
        result = await self._session.scalars(
            select(ExerciseModel)
            .where(ExerciseModel.course == course_id)
            .order_by(ExerciseModel.order_index.asc()),
        )
        return [await self._to_domain(model) for model in result.all()]

    async def get_exercise_by_id(self, exercise_id: UUID) -> Exercise | None:
        """Return an exercise by id if it exists."""
        model = await self._session.get(ExerciseModel, exercise_id)
        if model is None:
            return None
        return await self._to_domain(model)

    async def set_telegram_file_id(
        self,
        exercise_id: UUID,
        telegram_file_id: str,
    ) -> Exercise | None:
        """Cache the Telegram file id; ``None`` if the exercise is missing."""
        model = await self._session.get(ExerciseModel, exercise_id)
        if model is None:
            return None
        model.telegram_file_id = telegram_file_id
        await self._session.flush()
        return await self._to_domain(model)

    async def _to_domain(self, model: ExerciseModel) -> Exercise:
        """Map SQLAlchemy exercise model to domain entity, resolving its video."""
        return Exercise(
            id=model.id,
            course_id=model.course,
            title=model.title,
            description=model.description,
            repetitions=model.repetitions,
            order_index=model.order_index,
            video_object_key=await self._files.resolve(model.video),
            telegram_file_id=model.telegram_file_id,
        )
