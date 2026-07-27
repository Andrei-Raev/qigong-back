"""Notification outbox and admin subscriber/broadcast endpoint tests."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fakes_notifications import (
    FakeNotificationRepository,
    notification_service,
)
from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import get_notification_service
from qigong_back.domain.features.notifications.entities import (
    ActiveSubscriber,
    ExpiringSubscription,
    NotificationType,
)
from qigong_back.infra.config import get_settings

ADMIN_KEY = "secret-admin-for-tests"
BOT_KEY = "secret-bot-for-tests"
USER_A = UUID("11111111-1111-1111-1111-111111111111")
USER_B = UUID("22222222-2222-2222-2222-222222222222")
COURSE_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
EXERCISE_ID = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")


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


def _subscriber(user_id: UUID, telegram_id: int | None) -> ActiveSubscriber:
    now = datetime.now(tz=UTC)
    return ActiveSubscriber(
        user_id=user_id,
        telegram_id=telegram_id,
        username=f"user{telegram_id}",
        first_name="Name",
        plan_type="bot_monthly",
        expires_at=now + timedelta(days=20),
    )


async def test_pending_requires_bot_key(app: FastAPI, client: AsyncClient) -> None:
    """Pending endpoint rejects requests without the bot service key."""
    app.dependency_overrides[get_notification_service] = lambda: notification_service()

    response = await client.get("/api/v1/bot/notifications/pending")

    assert response.status_code == 401


async def test_ack_requires_bot_key(app: FastAPI, client: AsyncClient) -> None:
    """Ack endpoint rejects requests without the bot service key."""
    app.dependency_overrides[get_notification_service] = lambda: notification_service()

    response = await client.post(
        "/api/v1/bot/notifications/ack",
        json={"ids": [str(uuid4())]},
    )

    assert response.status_code == 401


async def test_pending_ack_round_trip(app: FastAPI, client: AsyncClient) -> None:
    """A queued notification is listed once, then disappears after ack."""
    repo = FakeNotificationRepository(telegram_ids={USER_A: 555})
    await repo.enqueue(USER_A, NotificationType.WELCOME, {})
    service = notification_service(notification_repo=repo, telegram_ids={USER_A: 555})
    app.dependency_overrides[get_notification_service] = lambda: service

    pending = await client.get(
        "/api/v1/bot/notifications/pending",
        headers={"X-Bot-Key": BOT_KEY},
    )
    assert pending.status_code == 200
    body = pending.json()
    assert len(body) == 1
    assert body[0]["telegram_id"] == 555
    assert body[0]["type"] == "welcome"
    assert body[0]["payload"] == {}
    notification_id = body[0]["id"]

    ack = await client.post(
        "/api/v1/bot/notifications/ack",
        headers={"X-Bot-Key": BOT_KEY},
        json={"ids": [notification_id]},
    )
    assert ack.status_code == 204

    after = await client.get(
        "/api/v1/bot/notifications/pending",
        headers={"X-Bot-Key": BOT_KEY},
    )
    assert after.status_code == 200
    assert after.json() == []


async def test_pending_skips_users_without_telegram_id(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Only notifications for users with a Telegram id are returned."""
    repo = FakeNotificationRepository(telegram_ids={USER_A: 555, USER_B: None})
    await repo.enqueue(USER_A, NotificationType.WELCOME, {})
    await repo.enqueue(USER_B, NotificationType.WELCOME, {})
    service = notification_service(
        notification_repo=repo,
        telegram_ids={USER_A: 555, USER_B: None},
    )
    app.dependency_overrides[get_notification_service] = lambda: service

    pending = await client.get(
        "/api/v1/bot/notifications/pending",
        headers={"X-Bot-Key": BOT_KEY},
    )

    assert pending.status_code == 200
    body = pending.json()
    assert len(body) == 1
    assert body[0]["telegram_id"] == 555


async def test_subscribers_requires_admin_key(app: FastAPI, client: AsyncClient) -> None:
    """Subscribers endpoint rejects requests without the admin key."""
    app.dependency_overrides[get_notification_service] = lambda: notification_service()

    response = await client.get("/api/v1/admin/subscribers?active=true")

    assert response.status_code == 401


async def test_subscribers_list_and_count(app: FastAPI, client: AsyncClient) -> None:
    """Subscribers endpoint returns active subscribers and their count."""
    subscribers = [_subscriber(USER_A, 555), _subscriber(USER_B, 777)]
    app.dependency_overrides[get_notification_service] = lambda: notification_service(
        subscribers=subscribers,
    )

    response = await client.get(
        "/api/v1/admin/subscribers?active=true",
        headers={"X-Admin-Key": ADMIN_KEY},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert {item["telegram_id"] for item in body["items"]} == {555, 777}
    assert body["items"][0]["plan_type"] == "bot_monthly"


async def test_broadcast_enqueues_for_every_active_subscriber(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Broadcast enqueues a notification per active subscriber and reports count."""
    repo = FakeNotificationRepository(telegram_ids={USER_A: 555, USER_B: 777})
    subscribers = [_subscriber(USER_A, 555), _subscriber(USER_B, 777)]
    service = notification_service(
        subscribers=subscribers,
        notification_repo=repo,
        telegram_ids={USER_A: 555, USER_B: 777},
    )
    app.dependency_overrides[get_notification_service] = lambda: service

    response = await client.post(
        "/api/v1/admin/broadcast",
        headers={"X-Admin-Key": ADMIN_KEY},
        json={"text": "Hello everyone"},
    )

    assert response.status_code == 200
    assert response.json() == {"queued": 2}
    broadcasts = [item for item in repo.items if item.type is NotificationType.BROADCAST]
    assert len(broadcasts) == 2
    assert all(item.payload == {"text": "Hello everyone"} for item in broadcasts)


async def test_broadcast_requires_admin_key(app: FastAPI, client: AsyncClient) -> None:
    """Broadcast endpoint rejects requests without the admin key."""
    app.dependency_overrides[get_notification_service] = lambda: notification_service()

    response = await client.post(
        "/api/v1/admin/broadcast",
        json={"text": "Hi"},
    )

    assert response.status_code == 401


async def test_enqueue_expiry_warnings_is_idempotent_per_period() -> None:
    """The expiry sweep enqueues at most one warning per subscription period."""
    now = datetime.now(tz=UTC)
    expires_at = now + timedelta(days=3)
    expiring = [
        ExpiringSubscription(
            subscription_id=uuid4(),
            user_id=USER_A,
            expires_at=expires_at,
        ),
    ]
    repo = FakeNotificationRepository(telegram_ids={USER_A: 555})
    service = notification_service(notification_repo=repo, expiring=expiring)

    first = await service.enqueue_expiry_warnings()
    second = await service.enqueue_expiry_warnings()

    assert first == 1
    assert second == 0
    warnings = [item for item in repo.items if item.type is NotificationType.EXPIRY_3D]
    assert len(warnings) == 1
    assert warnings[0].payload == {"expires_at": expires_at.isoformat()}
