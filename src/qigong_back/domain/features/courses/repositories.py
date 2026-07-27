"""Repository contracts for the course feature (read-only over Directus)."""

from typing import Protocol
from uuid import UUID

from qigong_back.domain.features.courses.entities import Course, Exercise


class CourseRepository(Protocol):
    """Read contract for courses."""

    async def list_courses(self) -> list[Course]:
        """Return all available courses ordered for display."""

    async def get_course_by_id(self, course_id: UUID) -> Course | None:
        """Return a course by id if it exists."""


class ExerciseRepository(Protocol):
    """Read contract for exercises, plus the bot's Telegram-id cache write."""

    async def list_exercises_by_course(self, course_id: UUID) -> list[Exercise]:
        """Return all exercises that belong to a course, ordered for display."""

    async def get_exercise_by_id(self, exercise_id: UUID) -> Exercise | None:
        """Return an exercise by id if it exists."""

    async def set_telegram_file_id(
        self,
        exercise_id: UUID,
        telegram_file_id: str,
    ) -> Exercise | None:
        """Cache the Telegram file id; ``None`` if the exercise is missing."""
