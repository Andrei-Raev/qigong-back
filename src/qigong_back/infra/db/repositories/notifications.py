"""SQLAlchemy notification outbox and subscriber repositories."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.notifications.entities import (
    ActiveSubscriber,
    ExpiringSubscription,
    NotificationType,
    PendingNotification,
)
from qigong_back.domain.features.notifications.repositories import (
    NotificationRepository,
    SubscriberRepository,
)
from qigong_back.infra.db.models.bot_notification import (
    BotNotificationModel,
    NotificationStatusEnum,
    NotificationTypeEnum,
)
from qigong_back.infra.db.models.subscription import SubscriptionModel
from qigong_back.infra.db.models.user import UserModel


class SqlAlchemyNotificationRepository(NotificationRepository):
    """SQLAlchemy implementation of the notification outbox contract."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def enqueue(
        self,
        user_id: UUID,
        notification_type: NotificationType,
        payload: dict[str, Any],
    ) -> None:
        """Append a pending notification for a user."""
        model = BotNotificationModel(
            id=uuid4(),
            user_id=user_id,
            type=NotificationTypeEnum(notification_type.value),
            payload=payload,
            status=NotificationStatusEnum.PENDING,
            created_at=datetime.now(tz=UTC),
        )
        self._session.add(model)
        await self._session.flush()

    async def list_pending(self, limit: int) -> list[PendingNotification]:
        """Return pending notifications with non-null recipient Telegram ids."""
        stmt = (
            select(BotNotificationModel, UserModel.telegram_id)
            .join(UserModel, BotNotificationModel.user_id == UserModel.id)
            .where(
                BotNotificationModel.status == NotificationStatusEnum.PENDING,
                UserModel.telegram_id.is_not(None),
            )
            .order_by(BotNotificationModel.created_at.asc())
            .limit(limit)
        )
        rows = await self._session.execute(stmt)
        result: list[PendingNotification] = []
        for model, telegram_id in rows.all():
            result.append(
                PendingNotification(
                    id=model.id,
                    telegram_id=telegram_id,
                    type=NotificationType(model.type.value),
                    payload=dict(model.payload),
                ),
            )
        return result

    async def mark_sent(self, ids: list[UUID]) -> None:
        """Mark the given notifications as sent."""
        if not ids:
            return
        stmt = select(BotNotificationModel).where(BotNotificationModel.id.in_(ids))
        models = await self._session.scalars(stmt)
        for model in models.all():
            model.status = NotificationStatusEnum.SENT
        await self._session.flush()

    async def expiry_3d_exists(self, user_id: UUID, expires_at: object) -> bool:
        """Return whether an ``expiry_3d`` was already queued for this period."""
        if not isinstance(expires_at, datetime):
            return False
        stmt = select(BotNotificationModel.id).where(
            BotNotificationModel.user_id == user_id,
            BotNotificationModel.type == NotificationTypeEnum.EXPIRY_3D,
            BotNotificationModel.payload["expires_at"].astext == expires_at.isoformat(),
        )
        existing = await self._session.scalar(stmt)
        return existing is not None


class SqlAlchemySubscriberRepository(SubscriberRepository):
    """SQLAlchemy read model over users with valid subscriptions."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def list_active_subscribers(self) -> list[ActiveSubscriber]:
        """Return all users whose subscription is valid right now."""
        now = datetime.now(tz=UTC)
        stmt = (
            select(SubscriptionModel, UserModel)
            .join(UserModel, SubscriptionModel.user_id == UserModel.id)
            .where(
                SubscriptionModel.is_active.is_(True),
                SubscriptionModel.expires_at > now,
            )
            .order_by(SubscriptionModel.expires_at.desc())
        )
        rows = await self._session.execute(stmt)
        result: list[ActiveSubscriber] = []
        for subscription, user in rows.all():
            result.append(
                ActiveSubscriber(
                    user_id=user.id,
                    telegram_id=user.telegram_id,
                    username=user.username,
                    first_name=user.first_name,
                    plan_type=subscription.plan_type.value,
                    expires_at=subscription.expires_at,
                ),
            )
        return result

    async def list_active_subscriber_ids(self) -> list[UUID]:
        """Return distinct user ids of every currently-valid subscription."""
        now = datetime.now(tz=UTC)
        stmt = (
            select(SubscriptionModel.user_id)
            .where(
                SubscriptionModel.is_active.is_(True),
                SubscriptionModel.expires_at > now,
            )
            .distinct()
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def list_subscriptions_expiring_on(
        self,
        target_date: object,
    ) -> list[ExpiringSubscription]:
        """Return valid subscriptions whose ``expires_at`` falls on a date."""
        from datetime import date

        if not isinstance(target_date, date):
            return []
        day_start = datetime.combine(
            target_date,
            datetime.min.time(),
            tzinfo=UTC,
        )
        day_end = day_start + timedelta(days=1)
        stmt = select(SubscriptionModel).where(
            SubscriptionModel.is_active.is_(True),
            SubscriptionModel.expires_at >= day_start,
            SubscriptionModel.expires_at < day_end,
        )
        models = await self._session.scalars(stmt)
        return [
            ExpiringSubscription(
                subscription_id=model.id,
                user_id=model.user_id,
                expires_at=model.expires_at,
            )
            for model in models.all()
        ]
