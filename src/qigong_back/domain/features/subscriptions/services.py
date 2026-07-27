"""Business services for subscription and access-control use cases."""

from typing import ClassVar
from uuid import UUID

from qigong_back.domain.features.subscriptions.entities import (
    PlanType,
    SubscriptionPlan,
    UserSubscription,
)
from qigong_back.domain.features.subscriptions.exceptions import AccessDeniedError
from qigong_back.domain.features.subscriptions.repositories import SubscriptionRepository


class SubscriptionService:
    """Subscription management and paid-content access checks."""

    PLANS: ClassVar[dict[PlanType, SubscriptionPlan]] = {
        PlanType.FREE: SubscriptionPlan(
            plan_type=PlanType.FREE,
            name="Бесплатный",
            price_rub=0,
            duration_days=0,
            is_active=False,
        ),
        PlanType.PROMO_MONTHLY: SubscriptionPlan(
            plan_type=PlanType.PROMO_MONTHLY,
            name="Акционная подписка",
            price_rub=50,
            duration_days=30,
            is_active=True,
        ),
        PlanType.STANDARD_MONTHLY: SubscriptionPlan(
            plan_type=PlanType.STANDARD_MONTHLY,
            name="Ежемесячная подписка",
            price_rub=450,
            duration_days=30,
            is_active=True,
        ),
        PlanType.BOT_MONTHLY: SubscriptionPlan(
            plan_type=PlanType.BOT_MONTHLY,
            name="Клуб Цигун с Дианой",  # noqa: RUF001
            price_rub=450,
            duration_days=30,
            is_active=True,
            listed=False,
        ),
    }

    def __init__(self, repo: SubscriptionRepository, all_free_mode: bool) -> None:
        """Initialize service with repository and rollout mode switch."""
        self._repo = repo
        self._all_free_mode = all_free_mode

    @property
    def all_free_mode(self) -> bool:
        """Return rollout mode that bypasses subscription checks."""
        return self._all_free_mode

    def list_active_plans(self) -> list[SubscriptionPlan]:
        """Return plans visible in the public app catalog."""
        return [plan for plan in self.PLANS.values() if plan.is_active and plan.listed]

    async def get_user_subscription(self, user_id: UUID) -> UserSubscription | None:
        """Return active user subscription if one exists."""
        return await self._repo.get_active_subscription(user_id)

    async def check_access(self, user_id: UUID) -> None:
        """Validate access to paid content for a user."""
        if self._all_free_mode:
            return

        subscription = await self._repo.get_active_subscription(user_id)
        if subscription is None or not subscription.is_valid:
            raise AccessDeniedError

    async def grant_subscription(self, user_id: UUID, plan_type: PlanType) -> UserSubscription:
        """Create subscription for user (used by admin flows)."""
        plan = self.PLANS[plan_type]
        return await self._repo.create_subscription(
            user_id=user_id,
            plan_type=plan_type,
            duration_days=plan.duration_days,
        )

    async def revoke_subscription(self, subscription_id: UUID) -> None:
        """Deactivate a subscription by id (admin)."""
        await self._repo.revoke_subscription(subscription_id)

    async def cancel_subscription(self, user_id: UUID) -> UserSubscription | None:
        """Disable auto-renew on the user's active subscription.

        Access (``is_active``/``is_valid``) is preserved until ``expires_at``.
        Returns the updated subscription, or ``None`` when the user has no
        active subscription. Idempotent: cancelling an already-cancelled
        subscription returns it unchanged.
        """
        subscription = await self._repo.get_active_subscription(user_id)
        if subscription is None:
            return None
        if not subscription.auto_renew:
            return subscription
        return await self._repo.cancel_auto_renew(subscription.id)
