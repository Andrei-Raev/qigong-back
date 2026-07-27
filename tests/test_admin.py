"""Admin API tests (operational endpoints only).

Content management moved to Directus, so the admin surface is limited to
granting/revoking subscriptions and the subscriber broadcast/list endpoints.
"""

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fakes_notifications import FakeNotificationRepository, notification_service
from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import (
    get_notification_service,
    get_subscription_service,
)
from qigong_back.domain.features.notifications.entities import NotificationType
from qigong_back.domain.features.subscriptions.entities import PlanType, UserSubscription
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.infra.auth import JwtTokenService
from qigong_back.infra.config import get_settings

ADMIN_KEY = "secret-admin-for-tests"
USER_ID = UUID("11111111-2222-3333-4444-555555555555")


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """App with admin API key from the environment."""
    monkeypatch.setenv("ADMIN_API_KEY", ADMIN_KEY)
    get_settings.cache_clear()
    from qigong_back.application.app import create_app

    application = create_app()
    yield application
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _clear_dependency_overrides(app: FastAPI) -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


class AdminFakeSubscriptionRepository:
    """Subscription storage keyed by user id."""

    def __init__(self) -> None:
        self._by_user: dict[UUID, UserSubscription] = {}

    async def get_active_subscription(self, user_id: UUID) -> UserSubscription | None:
        sub = self._by_user.get(user_id)
        if sub is None or not sub.is_valid:
            return None
        return sub

    async def create_subscription(
        self,
        user_id: UUID,
        plan_type: PlanType,
        duration_days: int,
    ) -> UserSubscription:
        now = datetime.now(tz=UTC)
        subscription = UserSubscription(
            id=uuid4(),
            user_id=user_id,
            plan_type=plan_type,
            started_at=now,
            expires_at=now + timedelta(days=duration_days),
            is_active=True,
        )
        self._by_user[user_id] = subscription
        return subscription

    async def revoke_subscription(self, subscription_id: UUID) -> None:
        for user_id, sub in list(self._by_user.items()):
            if sub.id == subscription_id:
                self._by_user[user_id] = replace(sub, is_active=False)
                return

    async def cancel_auto_renew(self, subscription_id: UUID) -> UserSubscription | None:
        for user_id, sub in list(self._by_user.items()):
            if sub.id == subscription_id:
                updated = replace(sub, auto_renew=False)
                self._by_user[user_id] = updated
                return updated
        return None


def _auth_headers(user_id: UUID = USER_ID) -> dict[str, str]:
    settings = get_settings()
    token_service = JwtTokenService(
        secret=settings.auth.jwt_secret,
        algorithm=settings.auth.jwt_algorithm,
        expires_hours=settings.auth.jwt_expires_hours,
    )
    access_token = token_service.create_access_token(user_id)
    return {"Authorization": f"Bearer {access_token}"}


async def test_admin_grant_missing_key_returns_401(client: AsyncClient) -> None:
    """The admin surface rejects requests without a key."""
    response = await client.post(
        "/api/v1/admin/subscriptions/grant",
        json={"user_id": str(USER_ID), "plan_type": "promo_monthly"},
    )
    assert response.status_code == 401


async def test_admin_grant_wrong_key_returns_401(client: AsyncClient) -> None:
    """The admin surface rejects requests with a wrong key."""
    response = await client.post(
        "/api/v1/admin/subscriptions/grant",
        headers={"X-Admin-Key": "wrong"},
        json={"user_id": str(USER_ID), "plan_type": "promo_monthly"},
    )
    assert response.status_code == 401


async def test_admin_grant_subscription_visible_on_me(app: FastAPI, client: AsyncClient) -> None:
    repo = AdminFakeSubscriptionRepository()
    app.dependency_overrides[get_subscription_service] = lambda: SubscriptionService(
        repo=repo,
        all_free_mode=False,
    )
    app.dependency_overrides[get_notification_service] = lambda: notification_service()

    grant = await client.post(
        "/api/v1/admin/subscriptions/grant",
        headers={"X-Admin-Key": ADMIN_KEY},
        json={"user_id": str(USER_ID), "plan_type": "promo_monthly"},
    )
    assert grant.status_code == 200
    payload = grant.json()
    assert payload["user_id"] == str(USER_ID)
    assert payload["plan_type"] == "promo_monthly"

    me = await client.get(
        "/api/v1/users/me/subscription",
        headers=_auth_headers(USER_ID),
    )
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["plan_type"] == "promo_monthly"
    assert me_body["is_valid"] is True


async def test_admin_grant_bot_monthly_subscription(app: FastAPI, client: AsyncClient) -> None:
    repo = AdminFakeSubscriptionRepository()
    app.dependency_overrides[get_subscription_service] = lambda: SubscriptionService(
        repo=repo,
        all_free_mode=False,
    )
    app.dependency_overrides[get_notification_service] = lambda: notification_service()

    grant = await client.post(
        "/api/v1/admin/subscriptions/grant",
        headers={"X-Admin-Key": ADMIN_KEY},
        json={"user_id": str(USER_ID), "plan_type": "bot_monthly"},
    )
    assert grant.status_code == 200
    payload = grant.json()
    assert payload["user_id"] == str(USER_ID)
    assert payload["plan_type"] == "bot_monthly"

    me = await client.get(
        "/api/v1/users/me/subscription",
        headers=_auth_headers(USER_ID),
    )
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["plan_type"] == "bot_monthly"
    assert me_body["is_valid"] is True
    assert me_body["auto_renew"] is True


async def test_admin_grant_enqueues_welcome_notification(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Granting a subscription enqueues a welcome notification for the user."""
    repo = AdminFakeSubscriptionRepository()
    app.dependency_overrides[get_subscription_service] = lambda: SubscriptionService(
        repo=repo,
        all_free_mode=False,
    )
    notification_repo = FakeNotificationRepository()
    app.dependency_overrides[get_notification_service] = lambda: notification_service(
        notification_repo=notification_repo,
    )

    grant = await client.post(
        "/api/v1/admin/subscriptions/grant",
        headers={"X-Admin-Key": ADMIN_KEY},
        json={"user_id": str(USER_ID), "plan_type": "bot_monthly"},
    )

    assert grant.status_code == 200
    welcomes = [item for item in notification_repo.items if item.type is NotificationType.WELCOME]
    assert len(welcomes) == 1
    assert welcomes[0].user_id == USER_ID
    assert welcomes[0].payload == {}
