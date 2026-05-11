"""SQLAlchemy course and exercise repositories."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.courses.entities import Course, Exercise
from qigong_back.domain.features.courses.repositories import (
    CourseRepository,
    ExerciseRepository,
)
from qigong_back.infra.db.models.course import CourseModel
from qigong_back.infra.db.models.exercise import ExerciseModel


class SqlAlchemyCourseRepository(CourseRepository):
    """SQLAlchemy implementation of the course repository contract."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def list_courses(self) -> list[Course]:
        """Return all courses ordered by display index."""
        exercise_count = func.count(ExerciseModel.id).label("exercise_count")
        stmt = (
            select(CourseModel, exercise_count)
            .outerjoin(ExerciseModel, ExerciseModel.course_id == CourseModel.id)
            .group_by(CourseModel.id)
            .order_by(CourseModel.order_index.asc())
        )
        result = await self._session.execute(stmt)
        return [self._to_domain(model, count) for model, count in result.all()]

    async def get_course_by_id(self, course_id: UUID) -> Course | None:
        """Return a course by id if it exists."""
        exercise_count = func.count(ExerciseModel.id).label("exercise_count")
        stmt = (
            select(CourseModel, exercise_count)
            .outerjoin(ExerciseModel, ExerciseModel.course_id == CourseModel.id)
            .where(CourseModel.id == course_id)
            .group_by(CourseModel.id)
        )
        row = (await self._session.execute(stmt)).one_or_none()
        if row is None:
            return None
        model, count = row
        return self._to_domain(model, count)

    @staticmethod
    def _to_domain(model: CourseModel, exercise_count: int) -> Course:
        """Map SQLAlchemy course model to domain entity."""
        return Course(
            id=model.id,
            title=model.title,
            description=model.description,
            for_whom=model.for_whom,
            how_to_practice=model.how_to_practice,
            is_free=model.is_free,
            preview_image_key=model.preview_image_key,
            exercise_count=exercise_count,
        )


class SqlAlchemyExerciseRepository(ExerciseRepository):
    """SQLAlchemy implementation of the exercise repository contract."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def list_exercises_by_course(self, course_id: UUID) -> list[Exercise]:
        """Return exercises belonging to a course ordered by display index."""
        result = await self._session.scalars(
            select(ExerciseModel)
            .where(ExerciseModel.course_id == course_id)
            .order_by(ExerciseModel.order_index.asc()),
        )
        return [self._to_domain(model) for model in result.all()]

    async def get_exercise_by_id(self, exercise_id: UUID) -> Exercise | None:
        """Return an exercise by id if it exists."""
        model = await self._session.get(ExerciseModel, exercise_id)
        if model is None:
            return None
        return self._to_domain(model)

    @staticmethod
    def _to_domain(model: ExerciseModel) -> Exercise:
        """Map SQLAlchemy exercise model to domain entity."""
        return Exercise(
            id=model.id,
            course_id=model.course_id,
            title=model.title,
            description=model.description,
            repetitions=model.repetitions,
            order_index=model.order_index,
            video_object_key=model.video_object_key,
        )
