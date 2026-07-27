"""Bot notification outbox database model."""

import enum
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import AppBase, UUIDPrimaryKeyMixin, enum_values


class NotificationTypeEnum(enum.StrEnum):
    """Persisted notification type values."""

    NEW_PRACTICE = "new_practice"
    EXPIRY_3D = "expiry_3d"
    WELCOME = "welcome"
    BROADCAST = "broadcast"


class NotificationStatusEnum(enum.StrEnum):
    """Persisted notification delivery status values."""

    PENDING = "pending"
    SENT = "sent"


class BotNotificationModel(UUIDPrimaryKeyMixin, AppBase):
    """A queued notification the bot poller delivers to a Telegram user."""

    __tablename__ = "bot_notifications"

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[NotificationTypeEnum] = mapped_column(
        SAEnum(
            NotificationTypeEnum,
            name="notification_type_enum",
            values_callable=enum_values,
            inherit_schema=True,
        ),
        nullable=False,
    )
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[NotificationStatusEnum] = mapped_column(
        SAEnum(
            NotificationStatusEnum,
            name="notification_status_enum",
            values_callable=enum_values,
            inherit_schema=True,
        ),
        nullable=False,
        default=NotificationStatusEnum.PENDING,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
