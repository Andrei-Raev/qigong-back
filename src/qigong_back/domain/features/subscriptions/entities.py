"""Domain entities for subscription plans and user subscriptions."""

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID


class PlanType(StrEnum):
    """Supported subscription plan types."""

    FREE = "free"
    PROMO_MONTHLY = "promo_monthly"
    STANDARD_MONTHLY = "standard_monthly"
    BOT_MONTHLY = "bot_monthly"


@dataclass(frozen=True, slots=True)
class SubscriptionPlan:
    """Configuration for a subscription plan offered to users."""

    plan_type: PlanType
    name: str
    price_rub: int
    duration_days: int
    is_active: bool
    # Whether the plan appears in the public app catalog (GET /subscriptions/plans).
    listed: bool = True


@dataclass(frozen=True, slots=True)
class UserSubscription:
    """A subscription granted to a specific user."""

    id: UUID
    user_id: UUID
    plan_type: PlanType
    started_at: datetime
    expires_at: datetime
    is_active: bool
    auto_renew: bool = True

    @property
    def is_valid(self) -> bool:
        """Return whether subscription is active and not expired."""
        return self.is_active and self.expires_at > datetime.now(tz=UTC)
