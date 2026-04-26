"""Repository contracts for the lesson feature."""

from typing import Protocol

from qigong_back.domain.features.lessons.entities import Lesson


class LessonRepository(Protocol):
    """Storage contract required by lesson domain services."""

    async def list_lessons(self) -> list[Lesson]:
        """Return all available lessons ordered for display."""
