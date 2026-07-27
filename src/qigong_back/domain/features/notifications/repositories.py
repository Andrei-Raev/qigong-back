"""Repository contracts for the notifications feature."""

from typing import Any, Protocol
from uuid import UUID

from qigong_back.domain.features.notifications.entities import (
    ActiveSubscriber,
    ExpiringSubscription,
    NotificationType,
    PendingNotification,
)


class NotificationRepository(Protocol):
    """Storage contract for the notification outbox."""

    async def enqueue(
        self,
        user_id: UUID,
        notification_type: NotificationType,
        payload: dict[str, Any],
    ) -> None:
        """Append a pending notification for a user."""

    async def list_pending(self, limit: int) -> list[PendingNotification]:
        """Return pending notifications joined to recipients' Telegram ids.

        Only rows whose user has a non-null ``telegram_id`` are returned.
        """

    async def mark_sent(self, ids: list[UUID]) -> None:
        """Mark the given notifications as sent (idempotent)."""

    async def expiry_3d_exists(self, user_id: UUID, expires_at: object) -> bool:
        """Return whether an ``expiry_3d`` was already queued for this period."""


class SubscriberRepository(Protocol):
    """Read model over users with currently-valid subscriptions."""

    async def list_active_subscribers(self) -> list[ActiveSubscriber]:
        """Return all users whose subscription is valid right now."""

    async def list_active_subscriber_ids(self) -> list[UUID]:
        """Return user ids of every currently-valid subscription."""

    async def list_subscriptions_expiring_on(
        self,
        target_date: object,
    ) -> list[ExpiringSubscription]:
        """Return valid subscriptions whose ``expires_at`` falls on a date."""
