"""Bot service (X-Bot-Key) endpoint tests."""

from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from fakes_documents import intro_service
from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import (
    get_course_service,
    get_intro_video_service,
)
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.intro.entities import IntroVideo
from qigong_back.infra.config import get_settings

ADMIN_KEY = "secret-admin-for-tests"
BOT_KEY = "secret-bot-for-tests"
COURSE_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
EXERCISE_ID = UUID("11111111-1111-1111-1111-111111111111")


def _course_service_with_exercise(*, with_exercise: bool) -> CourseService:
    """Build a CourseService whose exercise repo may hold one exercise."""
    from test_courses import (
        FakeCourseRepository,
        FakeExerciseRepository,
        FakeUrlSigner,
        _make_course,
        _make_exercise,
    )

    course = _make_course(course_id=COURSE_ID)
    exercises = (
        [_make_exercise(exercise_id=EXERCISE_ID, course_id=COURSE_ID)] if with_exercise else []
    )
    signer = FakeUrlSigner()
    return CourseService(
        course_repo=FakeCourseRepository([course]),
        exercise_repo=FakeExerciseRepository(exercises),
        video_signer=signer,
        image_signer=signer,
        video_url_expires_seconds=900,
        image_url_expires_seconds=900,
    )


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """App with admin and bot service keys from the environment."""
    monkeypatch.setenv("ADMIN_API_KEY", ADMIN_KEY)
    monkeypatch.setenv("BOT_API_KEY", BOT_KEY)
    get_settings.cache_clear()
    from qigong_back.application.app import create_app

    application = create_app()
    yield application
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _clear_dependency_overrides(app: FastAPI) -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


async def test_get_intro_requires_bot_key(app: FastAPI, client: AsyncClient) -> None:
    """Intro endpoint rejects requests without the bot service key."""
    app.dependency_overrides[get_intro_video_service] = lambda: intro_service(None)

    response = await client.get("/api/v1/bot/intro")

    assert response.status_code == 401


async def test_get_intro_no_intro_configured_returns_nulls(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """No configured intro yields all-null fields (not a fallback)."""
    app.dependency_overrides[get_intro_video_service] = lambda: intro_service(None)

    response = await client.get("/api/v1/bot/intro", headers={"X-Bot-Key": BOT_KEY})

    assert response.status_code == 200
    assert response.json() == {
        "telegram_file_id": None,
        "video_url": None,
        "video_url_expires_in": None,
    }


async def test_get_intro_presigned_url_when_no_file_id(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Configured intro without a cached file id returns a presigned URL."""
    intro = IntroVideo(object_key="videos/intro/abc.mp4", telegram_file_id=None)
    app.dependency_overrides[get_intro_video_service] = lambda: intro_service(intro)

    response = await client.get("/api/v1/bot/intro", headers={"X-Bot-Key": BOT_KEY})

    assert response.status_code == 200
    body = response.json()
    assert body["telegram_file_id"] is None
    assert body["video_url"] == "https://storage.local/videos/intro/abc.mp4?expires=900"
    assert body["video_url_expires_in"] == 900


async def test_set_file_id_then_get_returns_file_id(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Caching the Telegram file id makes the next GET return it (round-trip)."""
    intro = IntroVideo(object_key="videos/intro/abc.mp4", telegram_file_id=None)
    service = intro_service(intro)
    app.dependency_overrides[get_intro_video_service] = lambda: service

    set_response = await client.post(
        "/api/v1/bot/intro/file-id",
        headers={"X-Bot-Key": BOT_KEY},
        json={"telegram_file_id": "BAACAgIAAxkBAAID"},
    )
    assert set_response.status_code == 204

    get_response = await client.get("/api/v1/bot/intro", headers={"X-Bot-Key": BOT_KEY})
    assert get_response.status_code == 200
    body = get_response.json()
    assert body["telegram_file_id"] == "BAACAgIAAxkBAAID"
    assert body["video_url"] is None
    assert body["video_url_expires_in"] is None


async def test_set_file_id_without_intro_returns_404(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Caching a file id when no intro is configured returns 404."""
    app.dependency_overrides[get_intro_video_service] = lambda: intro_service(None)

    response = await client.post(
        "/api/v1/bot/intro/file-id",
        headers={"X-Bot-Key": BOT_KEY},
        json={"telegram_file_id": "BAACAgIAAxkBAAID"},
    )

    assert response.status_code == 404


async def test_set_exercise_file_id_requires_bot_key(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Exercise file-id setter rejects requests without the bot service key."""
    app.dependency_overrides[get_course_service] = lambda: _course_service_with_exercise(
        with_exercise=True
    )

    response = await client.post(
        f"/api/v1/bot/exercises/{EXERCISE_ID}/file-id",
        json={"telegram_file_id": "BAACAgIAAxkBAAID"},
    )

    assert response.status_code == 401


async def test_set_exercise_file_id_persists_and_returns_204(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Caching the exercise file id persists it and returns 204 (round-trip)."""
    from test_courses import (
        _auth_headers,
        _free_subscription_service,
    )

    from qigong_back.application.dependencies import get_subscription_service

    service = _course_service_with_exercise(with_exercise=True)
    app.dependency_overrides[get_course_service] = lambda: service
    app.dependency_overrides[get_subscription_service] = lambda: _free_subscription_service()

    set_response = await client.post(
        f"/api/v1/bot/exercises/{EXERCISE_ID}/file-id",
        headers={"X-Bot-Key": BOT_KEY},
        json={"telegram_file_id": "BAACAgIAAxkBAAID-video"},
    )
    assert set_response.status_code == 204

    list_response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises",
        headers=_auth_headers(),
    )
    assert list_response.status_code == 200
    body = list_response.json()
    assert len(body) == 1
    assert body[0]["telegram_file_id"] == "BAACAgIAAxkBAAID-video"


async def test_set_exercise_file_id_missing_exercise_returns_404(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Caching a file id for an unknown exercise returns 404."""
    app.dependency_overrides[get_course_service] = lambda: _course_service_with_exercise(
        with_exercise=False
    )

    response = await client.post(
        f"/api/v1/bot/exercises/{uuid4()}/file-id",
        headers={"X-Bot-Key": BOT_KEY},
        json={"telegram_file_id": "BAACAgIAAxkBAAID"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Exercise not found."}
