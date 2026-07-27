"""Shared in-memory fakes for the notifications feature tests."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from qigong_back.domain.features.notifications.entities import (
    ActiveSubscriber,
    BotNotification,
    ExpiringSubscription,
    NotificationStatus,
    NotificationType,
    PendingNotification,
)
from qigong_back.domain.features.notifications.services import NotificationService


class FakeNotificationRepository:
    """In-memory notification outbox keyed by an ordered list."""

    def __init__(self, telegram_ids: dict[UUID, int | None] | None = None) -> None:
        self.items: list[BotNotification] = []
        self._telegram_ids = dict(telegram_ids or {})

    async def enqueue(
        self,
        user_id: UUID,
        notification_type: NotificationType,
        payload: dict[str, Any],
    ) -> None:
        self.items.append(
            BotNotification(
                id=uuid4(),
                user_id=user_id,
                type=notification_type,
                payload=dict(payload),
                status=NotificationStatus.PENDING,
                created_at=datetime.now(tz=UTC),
            ),
        )

    async def list_pending(self, limit: int) -> list[PendingNotification]:
        result: list[PendingNotification] = []
        for item in self.items:
            if item.status is not NotificationStatus.PENDING:
                continue
            telegram_id = self._telegram_ids.get(item.user_id)
            if telegram_id is None:
                continue
            result.append(
                PendingNotification(
                    id=item.id,
                    telegram_id=telegram_id,
                    type=item.type,
                    payload=item.payload,
                ),
            )
            if len(result) >= limit:
                break
        return result

    async def mark_sent(self, ids: list[UUID]) -> None:
        id_set = set(ids)
        for index, item in enumerate(self.items):
            if item.id in id_set:
                self.items[index] = BotNotification(
                    id=item.id,
                    user_id=item.user_id,
                    type=item.type,
                    payload=item.payload,
                    status=NotificationStatus.SENT,
                    created_at=item.created_at,
                )

    async def expiry_3d_exists(self, user_id: UUID, expires_at: object) -> bool:
        if not isinstance(expires_at, datetime):
            return False
        return any(
            item.user_id == user_id
            and item.type is NotificationType.EXPIRY_3D
            and item.payload.get("expires_at") == expires_at.isoformat()
            for item in self.items
        )


class FakeSubscriberRepository:
    """In-memory read model over active subscribers and expiring subscriptions."""

    def __init__(
        self,
        subscribers: list[ActiveSubscriber] | None = None,
        expiring: list[ExpiringSubscription] | None = None,
    ) -> None:
        self._subscribers = list(subscribers or [])
        self._expiring = list(expiring or [])

    async def list_active_subscribers(self) -> list[ActiveSubscriber]:
        return list(self._subscribers)

    async def list_active_subscriber_ids(self) -> list[UUID]:
        return [subscriber.user_id for subscriber in self._subscribers]

    async def list_subscriptions_expiring_on(
        self,
        target_date: object,  # noqa: ARG002
    ) -> list[ExpiringSubscription]:
        return list(self._expiring)


def notification_service(
    *,
    subscribers: list[ActiveSubscriber] | None = None,
    telegram_ids: dict[UUID, int | None] | None = None,
    expiring: list[ExpiringSubscription] | None = None,
    notification_repo: FakeNotificationRepository | None = None,
) -> NotificationService:
    """Build a NotificationService backed by in-memory fakes."""
    repo = notification_repo or FakeNotificationRepository(telegram_ids)
    return NotificationService(
        repo=repo,
        subscriber_repo=FakeSubscriberRepository(subscribers, expiring),
    )
