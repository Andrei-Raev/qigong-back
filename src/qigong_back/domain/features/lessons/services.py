"""Business services for lessons."""

from uuid import UUID

from qigong_back.domain.features.lessons.entities import Lesson, LessonVideoUrl
from qigong_back.domain.features.lessons.exceptions import (
    LessonNotFoundError,
    LessonVideoNotFoundError,
)
from qigong_back.domain.features.lessons.repositories import LessonRepository
from qigong_back.domain.features.lessons.storage import LessonVideoUrlSigner


class LessonService:
    """Lesson use cases."""

    def __init__(
        self,
        repository: LessonRepository,
        video_url_signer: LessonVideoUrlSigner,
        video_url_expires_seconds: int,
    ) -> None:
        """Initialize service with a lesson repository contract."""
        self._repository = repository
        self._video_url_signer = video_url_signer
        self._video_url_expires_seconds = video_url_expires_seconds

    async def list_lessons(self) -> list[Lesson]:
        """Return lessons sorted by their display order."""
        return await self._repository.list_lessons()

    async def get_lesson_video_url(self, lesson_id: UUID) -> LessonVideoUrl:
        """Return a temporary URL for a lesson video."""
        lesson = await self._repository.get_lesson_by_id(lesson_id)
        if lesson is None:
            raise LessonNotFoundError

        if lesson.video_object_key is None:
            raise LessonVideoNotFoundError

        url = self._video_url_signer.create_presigned_get_url(
            lesson.video_object_key,
            self._video_url_expires_seconds,
        )
        return LessonVideoUrl(url=url, expires_in=self._video_url_expires_seconds)
