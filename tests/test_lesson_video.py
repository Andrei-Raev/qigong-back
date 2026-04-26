"""Lesson video endpoint tests."""

from uuid import UUID

from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import get_lesson_service
from qigong_back.domain.features.lessons.entities import Lesson
from qigong_back.domain.features.lessons.services import LessonService

LESSON_ID = UUID("11111111-1111-1111-1111-111111111111")


class FakeLessonRepository:
    """In-memory lesson repository for API tests."""

    def __init__(self, lesson: Lesson | None) -> None:
        """Initialize repository with a single optional lesson."""
        self._lesson = lesson

    async def list_lessons(self) -> list[Lesson]:
        """Return configured lesson as a list."""
        if self._lesson is None:
            return []
        return [self._lesson]

    async def get_lesson_by_id(self, lesson_id: UUID) -> Lesson | None:
        """Return configured lesson when ids match."""
        if self._lesson is None or self._lesson.id != lesson_id:
            return None
        return self._lesson


class FakeVideoUrlSigner:
    """Fake video URL signer for API tests."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Return deterministic fake URL."""
        return f"https://storage.local/{object_key}?expires={expires_in}"


def override_lesson_service(lesson: Lesson | None) -> LessonService:
    """Build a lesson service with fake dependencies."""
    return LessonService(
        repository=FakeLessonRepository(lesson),
        video_url_signer=FakeVideoUrlSigner(),
        video_url_expires_seconds=900,
    )


async def test_lesson_video_endpoint_returns_presigned_url(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Lesson video endpoint should return a presigned URL."""
    lesson = Lesson(
        id=LESSON_ID,
        title="Intro",
        description=None,
        order_index=1,
        video_object_key="lessons/intro.mp4",
    )
    app.dependency_overrides[get_lesson_service] = lambda: override_lesson_service(lesson)

    response = await client.get(f"/api/v1/lessons/{LESSON_ID}/video")

    assert response.status_code == 200
    assert response.json() == {
        "url": "https://storage.local/lessons/intro.mp4?expires=900",
        "expires_in": 900,
    }


async def test_lesson_video_endpoint_returns_404_without_video(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Lesson video endpoint should return 404 when no video is attached."""
    lesson = Lesson(id=LESSON_ID, title="Intro", description=None, order_index=1)
    app.dependency_overrides[get_lesson_service] = lambda: override_lesson_service(lesson)

    response = await client.get(f"/api/v1/lessons/{LESSON_ID}/video")

    assert response.status_code == 404
    assert response.json() == {"detail": "Lesson video not found."}
