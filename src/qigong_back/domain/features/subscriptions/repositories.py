"""Repository contracts for subscription entities."""

from typing import Protocol
from uuid import UUID

from qigong_back.domain.features.subscriptions.entities import PlanType, UserSubscription


class SubscriptionRepository(Protocol):
    """Storage contract for user subscriptions."""

    async def get_active_subscription(self, user_id: UUID) -> UserSubscription | None:
        """Return latest active and non-expired subscription of a user."""

    async def create_subscription(
        self,
        user_id: UUID,
        plan_type: PlanType,
        duration_days: int,
    ) -> UserSubscription:
        """Create a subscription for a user."""

    async def revoke_subscription(self, subscription_id: UUID) -> None:
        """Deactivate an existing subscription."""

    async def cancel_auto_renew(self, subscription_id: UUID) -> UserSubscription | None:
        """Disable auto-renew on a subscription, keeping access until expiry."""
