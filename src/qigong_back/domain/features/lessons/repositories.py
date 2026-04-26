"""Repository contracts for the lesson feature."""

from typing import Protocol
from uuid import UUID

from qigong_back.domain.features.lessons.entities import Lesson


class LessonRepository(Protocol):
    """Storage contract required by lesson domain services."""

    async def list_lessons(self) -> list[Lesson]:
        """Return all available lessons ordered for display."""

    async def get_lesson_by_id(self, lesson_id: UUID) -> Lesson | None:
        """Return a lesson by id if it exists."""
