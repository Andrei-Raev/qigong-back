"""Business services for the notification outbox."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from qigong_back.domain.features.notifications.entities import (
    ActiveSubscriber,
    NotificationType,
    PendingNotification,
)
from qigong_back.domain.features.notifications.repositories import (
    NotificationRepository,
    SubscriberRepository,
)

# How many days ahead of expiry the warning notification fires.
EXPIRY_WARNING_DAYS = 3


class NotificationService:
    """Notification outbox use cases (enqueue, pending, ack, scheduler)."""

    def __init__(
        self,
        repo: NotificationRepository,
        subscriber_repo: SubscriberRepository,
    ) -> None:
        """Initialize service with notification and subscriber repositories."""
        self._repo = repo
        self._subscriber_repo = subscriber_repo

    async def list_pending(self, limit: int) -> list[PendingNotification]:
        """Return pending notifications with resolved Telegram ids."""
        return await self._repo.list_pending(limit)

    async def acknowledge(self, ids: list[UUID]) -> None:
        """Mark the given notifications as sent."""
        if not ids:
            return
        await self._repo.mark_sent(ids)

    async def list_active_subscribers(self) -> list[ActiveSubscriber]:
        """Return all users with a currently-valid subscription."""
        return await self._subscriber_repo.list_active_subscribers()

    async def enqueue_new_practice(
        self,
        course_id: UUID,
        exercise_id: UUID,
        title: str,
        description: str,
    ) -> int:
        """Enqueue ``new_practice`` for every active subscriber.

        Returns the number of notifications queued.
        """
        payload = {
            "course_id": str(course_id),
            "exercise_id": str(exercise_id),
            "title": title,
            "description": description,
        }
        user_ids = await self._subscriber_repo.list_active_subscriber_ids()
        for user_id in user_ids:
            await self._repo.enqueue(user_id, NotificationType.NEW_PRACTICE, payload)
        return len(user_ids)

    async def enqueue_welcome(self, user_id: UUID) -> None:
        """Enqueue a ``welcome`` notification for a freshly granted user."""
        await self._repo.enqueue(user_id, NotificationType.WELCOME, {})

    async def enqueue_broadcast(self, text: str) -> int:
        """Enqueue a ``broadcast`` for every active subscriber.

        Returns the number of notifications queued.
        """
        payload = {"text": text}
        subscribers = await self._subscriber_repo.list_active_subscribers()
        for subscriber in subscribers:
            await self._repo.enqueue(
                subscriber.user_id,
                NotificationType.BROADCAST,
                payload,
            )
        return len(subscribers)

    async def enqueue_expiry_warnings(self) -> int:
        """Enqueue ``expiry_3d`` for subscriptions expiring in ~3 days.

        Idempotent per subscription period: a warning is only queued once for a
        given ``expires_at``. Returns the number of notifications queued.
        """
        target_date = (datetime.now(tz=UTC) + timedelta(days=EXPIRY_WARNING_DAYS)).date()
        expiring = await self._subscriber_repo.list_subscriptions_expiring_on(target_date)
        queued = 0
        for subscription in expiring:
            already = await self._repo.expiry_3d_exists(
                subscription.user_id,
                subscription.expires_at,
            )
            if already:
                continue
            await self._repo.enqueue(
                subscription.user_id,
                NotificationType.EXPIRY_3D,
                {"expires_at": subscription.expires_at.isoformat()},
            )
            queued += 1
        return queued
