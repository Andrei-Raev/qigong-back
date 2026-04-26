"""Business services for lessons."""

from qigong_back.domain.features.lessons.entities import Lesson
from qigong_back.domain.features.lessons.repositories import LessonRepository


class LessonService:
    """Lesson use cases."""

    def __init__(self, repository: LessonRepository) -> None:
        """Initialize service with a lesson repository contract."""
        self._repository = repository

    async def list_lessons(self) -> list[Lesson]:
        """Return lessons sorted by their display order."""
        return await self._repository.list_lessons()
