"""Unified media endpoint tests."""

from uuid import UUID, uuid4

from fakes_media import media_url_service
from fastapi import FastAPI
from httpx import AsyncClient
from test_articles import ARTICLE_ID, _make_article
from test_courses import (
    COURSE_ID,
    EXERCISE_ID,
    _auth_headers,
    _make_course,
    _make_exercise,
)
from test_courses import (
    _override_service as course_override,
)

from qigong_back.application.dependencies import (
    get_course_service,
    get_media_url_service,
    get_subscription_service,
)
from qigong_back.domain.features.content_blocks.entities import ContentBlock
from qigong_back.domain.features.subscriptions.entities import PlanType, UserSubscription
from qigong_back.domain.features.subscriptions.services import SubscriptionService

PAID_COURSE_ID = UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")


class _EmptySubscriptionRepo:
    async def get_active_subscription(self, _user_id: UUID) -> UserSubscription | None:
        return None

    async def create_subscription(
        self,
        _user_id: UUID,
        _plan_type: PlanType,
        _duration_days: int,
    ) -> UserSubscription:
        raise NotImplementedError

    async def revoke_subscription(self, _subscription_id: UUID) -> None:
        return None


def _paid_subscription_service() -> SubscriptionService:
    return SubscriptionService(repo=_EmptySubscriptionRepo(), all_free_mode=False)


async def test_media_article_image_returns_presigned_url(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Unified article_image returns presigned URL."""
    article = _make_article(image_object_key="images/trainer.jpg")
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(articles=[article])

    response = await client.get(f"/api/v1/media/article_image/{ARTICLE_ID}")

    assert response.status_code == 200
    assert response.json() == {
        "url": "https://storage.local/images/trainer.jpg?expires=900",
        "expires_in": 900,
    }


async def test_media_course_preview_returns_404_without_key(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Unified course_preview returns 404 when preview key is missing."""
    course = _make_course(preview_image_key=None)
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(courses=[course])

    response = await client.get(f"/api/v1/media/course_preview/{COURSE_ID}")

    assert response.status_code == 404


async def test_media_unknown_resource_type_returns_422(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Unknown resource_type returns 422."""
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service()

    response = await client.get("/api/v1/media/unknown_type/some-id")

    assert response.status_code == 422


async def test_media_content_block_image_returns_url(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """content_block_image returns presigned URL when object key exists."""
    block = ContentBlock(id="home_main", payload={"hero_text": "Hi"})
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(
        blocks={"home_main": block},
        block_media={"home_main": "images/content-blocks/home_main/abc.jpg"},
    )

    response = await client.get("/api/v1/media/content_block_image/home_main")

    assert response.status_code == 200
    assert "images/content-blocks/home_main" in response.json()["url"]


async def test_media_exercise_video_without_jwt_returns_401(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """exercise_video requires authentication."""
    course = _make_course()
    exercise = _make_exercise()
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(
        courses=[course],
        exercises=[exercise],
    )
    app.dependency_overrides[get_course_service] = lambda: course_override([course], [exercise])

    response = await client.get(
        f"/api/v1/media/exercise_video/{EXERCISE_ID}",
        params={"parent_id": str(COURSE_ID)},
    )

    assert response.status_code == 401


async def test_media_exercise_video_free_course_returns_200(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """exercise_video on free course returns 200 with JWT."""
    course = _make_course(is_free=True)
    exercise = _make_exercise(video_object_key="videos/ex.mp4")
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(
        courses=[course],
        exercises=[exercise],
    )
    app.dependency_overrides[get_course_service] = lambda: course_override([course], [exercise])
    app.dependency_overrides[get_subscription_service] = lambda: _paid_subscription_service()

    response = await client.get(
        f"/api/v1/media/exercise_video/{EXERCISE_ID}",
        params={"parent_id": str(COURSE_ID)},
        headers=_auth_headers(),
    )

    assert response.status_code == 200


async def test_media_exercise_video_paid_without_subscription_returns_403(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """exercise_video on paid course without subscription returns 403."""
    paid_exercise_id = uuid4()
    course = _make_course(course_id=PAID_COURSE_ID, is_free=False)
    exercise = _make_exercise(
        course_id=PAID_COURSE_ID,
        exercise_id=paid_exercise_id,
    )
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(
        courses=[course],
        exercises=[exercise],
    )
    app.dependency_overrides[get_course_service] = lambda: course_override([course], [exercise])
    app.dependency_overrides[get_subscription_service] = lambda: _paid_subscription_service()

    response = await client.get(
        f"/api/v1/media/exercise_video/{paid_exercise_id}",
        params={"parent_id": str(PAID_COURSE_ID)},
        headers=_auth_headers(),
    )

    assert response.status_code == 403


async def test_media_exercise_video_without_parent_id_derives_course(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """exercise_video without parent_id resolves the parent course from the exercise."""
    course = _make_course(is_free=True)
    exercise = _make_exercise(video_object_key="videos/ex.mp4")
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(
        courses=[course],
        exercises=[exercise],
    )
    app.dependency_overrides[get_course_service] = lambda: course_override([course], [exercise])
    app.dependency_overrides[get_subscription_service] = lambda: _paid_subscription_service()

    response = await client.get(
        f"/api/v1/media/exercise_video/{EXERCISE_ID}",
        headers=_auth_headers(),
    )

    assert response.status_code == 200


async def test_get_exercise_free_course_returns_exercise(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """GET /exercises/{id} returns the exercise (with its course_id) on a free course."""
    course = _make_course(is_free=True)
    exercise = _make_exercise()
    app.dependency_overrides[get_course_service] = lambda: course_override([course], [exercise])
    app.dependency_overrides[get_subscription_service] = lambda: _paid_subscription_service()

    response = await client.get(
        f"/api/v1/exercises/{EXERCISE_ID}",
        headers=_auth_headers(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(EXERCISE_ID)
    assert body["course_id"] == str(COURSE_ID)


async def test_get_exercise_paid_without_subscription_returns_403(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """GET /exercises/{id} gates on the parent course: 403 without a subscription."""
    paid_exercise_id = uuid4()
    course = _make_course(course_id=PAID_COURSE_ID, is_free=False)
    exercise = _make_exercise(course_id=PAID_COURSE_ID, exercise_id=paid_exercise_id)
    app.dependency_overrides[get_course_service] = lambda: course_override([course], [exercise])
    app.dependency_overrides[get_subscription_service] = lambda: _paid_subscription_service()

    response = await client.get(
        f"/api/v1/exercises/{paid_exercise_id}",
        headers=_auth_headers(),
    )

    assert response.status_code == 403


async def test_legacy_article_image_still_works(app: FastAPI, client: AsyncClient) -> None:
    """Deprecated article image endpoint still returns presigned URL."""
    article = _make_article(image_object_key="images/trainer.jpg")
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(articles=[article])

    response = await client.get(f"/api/v1/articles/{ARTICLE_ID}/image")

    assert response.status_code == 200
    assert response.json()["expires_in"] == 900
