"""Notification outbox domain entities."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class NotificationType(StrEnum):
    """Kinds of bot notifications enqueued by the backend."""

    NEW_PRACTICE = "new_practice"
    EXPIRY_3D = "expiry_3d"
    WELCOME = "welcome"
    BROADCAST = "broadcast"


class NotificationStatus(StrEnum):
    """Delivery state of a queued notification."""

    PENDING = "pending"
    SENT = "sent"


@dataclass(frozen=True, slots=True)
class BotNotification:
    """A queued notification destined for a Telegram user."""

    id: UUID
    user_id: UUID
    type: NotificationType
    payload: dict[str, Any]
    status: NotificationStatus
    created_at: datetime


@dataclass(frozen=True, slots=True)
class PendingNotification:
    """A pending notification joined with its recipient's Telegram id."""

    id: UUID
    telegram_id: int
    type: NotificationType
    payload: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ActiveSubscriber:
    """A user with a currently-valid subscription (admin/broadcast view)."""

    user_id: UUID
    telegram_id: int | None
    username: str | None
    first_name: str | None
    plan_type: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class ExpiringSubscription:
    """A subscription due to expire, used to warn the user ahead of time."""

    subscription_id: UUID
    user_id: UUID
    expires_at: datetime
