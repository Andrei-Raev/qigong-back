"""Subscription and access-control endpoint tests."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import get_course_service, get_subscription_service
from qigong_back.domain.features.courses.entities import Course, Exercise
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.subscriptions.entities import PlanType, UserSubscription
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.infra.auth import JwtTokenService
from qigong_back.infra.config import get_settings

COURSE_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
USER_ID = UUID("11111111-2222-3333-4444-555555555555")


def _make_course(*, is_free: bool = True) -> Course:
    from test_courses import _make_course as make_course

    return make_course(
        course_id=COURSE_ID,
        is_free=is_free,
        preview_image_key=None,
        exercise_count=1,
    )


def _make_exercise() -> Exercise:
    return Exercise(
        id=uuid4(),
        course_id=COURSE_ID,
        title="Head tilts",
        description="Tilt your head gently to the left and right.",
        repetitions="8-10 reps",
        order_index=1,
        video_object_key="videos/exercise.mp4",
    )


class FakeCourseRepository:
    def __init__(self, courses: list[Course]) -> None:
        self._courses = courses

    async def list_courses(self) -> list[Course]:
        return list(self._courses)

    async def get_course_by_id(self, course_id: UUID) -> Course | None:
        for course in self._courses:
            if course.id == course_id:
                return course
        return None


class FakeExerciseRepository:
    def __init__(self, exercises: list[Exercise]) -> None:
        self._exercises = exercises

    async def list_exercises_by_course(self, course_id: UUID) -> list[Exercise]:
        return [exercise for exercise in self._exercises if exercise.course_id == course_id]

    async def get_exercise_by_id(self, exercise_id: UUID) -> Exercise | None:
        for exercise in self._exercises:
            if exercise.id == exercise_id:
                return exercise
        return None


class FakeUrlSigner:
    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        return f"https://storage.local/{object_key}?expires={expires_in}"


class FakeSubscriptionRepository:
    def __init__(self, subscription: UserSubscription | None) -> None:
        self._subscription = subscription

    async def get_active_subscription(self, user_id: UUID) -> UserSubscription | None:
        if self._subscription is None:
            return None
        if self._subscription.user_id != user_id:
            return None
        return self._subscription

    async def create_subscription(
        self,
        user_id: UUID,
        plan_type: PlanType,
        duration_days: int,
    ) -> UserSubscription:
        now = datetime.now(tz=UTC)
        self._subscription = UserSubscription(
            id=uuid4(),
            user_id=user_id,
            plan_type=plan_type,
            started_at=now,
            expires_at=now + timedelta(days=duration_days),
            is_active=True,
        )
        return self._subscription

    async def revoke_subscription(self, subscription_id: UUID) -> None:
        if self._subscription and self._subscription.id == subscription_id:
            self._subscription = UserSubscription(
                id=self._subscription.id,
                user_id=self._subscription.user_id,
                plan_type=self._subscription.plan_type,
                started_at=self._subscription.started_at,
                expires_at=self._subscription.expires_at,
                is_active=False,
                auto_renew=self._subscription.auto_renew,
            )

    async def cancel_auto_renew(self, subscription_id: UUID) -> UserSubscription | None:
        if self._subscription is None or self._subscription.id != subscription_id:
            return None
        self._subscription = UserSubscription(
            id=self._subscription.id,
            user_id=self._subscription.user_id,
            plan_type=self._subscription.plan_type,
            started_at=self._subscription.started_at,
            expires_at=self._subscription.expires_at,
            is_active=self._subscription.is_active,
            auto_renew=False,
        )
        return self._subscription


def _override_course_service(*, is_free: bool = True) -> CourseService:
    signer = FakeUrlSigner()
    return CourseService(
        course_repo=FakeCourseRepository([_make_course(is_free=is_free)]),
        exercise_repo=FakeExerciseRepository([_make_exercise()]),
        video_signer=signer,
        image_signer=signer,
        video_url_expires_seconds=900,
        image_url_expires_seconds=900,
    )


def _override_subscription_service(
    *,
    all_free_mode: bool,
    subscription: UserSubscription | None,
) -> SubscriptionService:
    return SubscriptionService(
        repo=FakeSubscriptionRepository(subscription),
        all_free_mode=all_free_mode,
    )


def _auth_headers(user_id: UUID = USER_ID) -> dict[str, str]:
    settings = get_settings()
    token_service = JwtTokenService(
        secret=settings.auth.jwt_secret,
        algorithm=settings.auth.jwt_algorithm,
        expires_hours=settings.auth.jwt_expires_hours,
    )
    access_token = token_service.create_access_token(user_id)
    return {"Authorization": f"Bearer {access_token}"}


def _active_subscription(user_id: UUID = USER_ID) -> UserSubscription:
    now = datetime.now(tz=UTC)
    return UserSubscription(
        id=uuid4(),
        user_id=user_id,
        plan_type=PlanType.PROMO_MONTHLY,
        started_at=now - timedelta(days=1),
        expires_at=now + timedelta(days=29),
        is_active=True,
    )


def _expired_subscription(user_id: UUID = USER_ID) -> UserSubscription:
    now = datetime.now(tz=UTC)
    return UserSubscription(
        id=uuid4(),
        user_id=user_id,
        plan_type=PlanType.PROMO_MONTHLY,
        started_at=now - timedelta(days=40),
        expires_at=now - timedelta(days=10),
        is_active=True,
    )


async def test_list_subscription_plans_returns_active_plans(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=True,
        subscription=None,
    )

    response = await client.get("/api/v1/subscriptions/plans")

    assert response.status_code == 200
    body = response.json()
    assert body["all_free_mode"] is True
    assert {plan["plan_type"] for plan in body["plans"]} == {
        "promo_monthly",
        "standard_monthly",
    }


async def test_list_exercises_requires_auth_token(app: FastAPI, client: AsyncClient) -> None:
    app.dependency_overrides[get_course_service] = _override_course_service
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=True,
        subscription=None,
    )

    response = await client.get(f"/api/v1/courses/{COURSE_ID}/exercises")

    assert response.status_code == 401


async def test_list_exercises_allows_access_in_all_free_mode(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_course_service] = _override_course_service
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=True,
        subscription=None,
    )

    response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises",
        headers=_auth_headers(),
    )

    assert response.status_code == 200


async def test_list_exercises_allows_free_course_without_subscription_when_paid_mode(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_course_service] = lambda: _override_course_service(
        is_free=True,
    )
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=False,
        subscription=None,
    )

    response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises",
        headers=_auth_headers(),
    )

    assert response.status_code == 200


async def test_list_exercises_denies_without_subscription_when_paid_mode(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_course_service] = lambda: _override_course_service(
        is_free=False,
    )
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=False,
        subscription=None,
    )

    response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises",
        headers=_auth_headers(),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Subscription required to access this content"


async def test_get_my_subscription_exposes_auto_renew(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=False,
        subscription=_active_subscription(),
    )

    response = await client.get(
        "/api/v1/users/me/subscription",
        headers=_auth_headers(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["auto_renew"] is True
    assert body["is_valid"] is True


async def test_cancel_subscription_disables_auto_renew_keeps_access(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=False,
        subscription=_active_subscription(),
    )

    response = await client.delete(
        "/api/v1/users/me/subscription",
        headers=_auth_headers(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["auto_renew"] is False
    # Access is preserved until expiry.
    assert body["is_valid"] is True


async def test_cancel_subscription_is_idempotent(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    service = _override_subscription_service(
        all_free_mode=False,
        subscription=_active_subscription(),
    )
    app.dependency_overrides[get_subscription_service] = lambda: service

    first = await client.delete(
        "/api/v1/users/me/subscription",
        headers=_auth_headers(),
    )
    second = await client.delete(
        "/api/v1/users/me/subscription",
        headers=_auth_headers(),
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["auto_renew"] is False
    assert second.json()["is_valid"] is True


async def test_cancel_subscription_without_active_returns_404(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=False,
        subscription=None,
    )

    response = await client.delete(
        "/api/v1/users/me/subscription",
        headers=_auth_headers(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "No active subscription"


async def test_list_exercises_allows_with_active_subscription_when_paid_mode(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_course_service] = lambda: _override_course_service(
        is_free=False,
    )
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=False,
        subscription=_active_subscription(),
    )

    response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises",
        headers=_auth_headers(),
    )

    assert response.status_code == 200


async def test_list_exercises_denies_with_expired_subscription_when_paid_mode(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_course_service] = lambda: _override_course_service(
        is_free=False,
    )
    app.dependency_overrides[get_subscription_service] = lambda: _override_subscription_service(
        all_free_mode=False,
        subscription=_expired_subscription(),
    )

    response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises",
        headers=_auth_headers(),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Subscription required to access this content"
