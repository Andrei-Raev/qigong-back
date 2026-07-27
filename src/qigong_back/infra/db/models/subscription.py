"""Subscription database model."""

import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import AppBase, TimestampMixin, UUIDPrimaryKeyMixin, enum_values


class PlanTypeEnum(enum.StrEnum):
    """Persisted subscription plan type values."""

    FREE = "free"
    PROMO_MONTHLY = "promo_monthly"
    STANDARD_MONTHLY = "standard_monthly"
    BOT_MONTHLY = "bot_monthly"


class SubscriptionModel(UUIDPrimaryKeyMixin, TimestampMixin, AppBase):
    """Persisted user subscription."""

    __tablename__ = "subscriptions"

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    plan_type: Mapped[PlanTypeEnum] = mapped_column(
        SAEnum(
            PlanTypeEnum,
            name="plan_type_enum",
            values_callable=enum_values,
            inherit_schema=True,
        ),
        nullable=False,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    auto_renew: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
