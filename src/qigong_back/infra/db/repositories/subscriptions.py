"""SQLAlchemy subscription repository."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.subscriptions.entities import PlanType, UserSubscription
from qigong_back.domain.features.subscriptions.repositories import SubscriptionRepository
from qigong_back.infra.db.models.subscription import PlanTypeEnum, SubscriptionModel


class SqlAlchemySubscriptionRepository(SubscriptionRepository):
    """SQLAlchemy implementation of the subscription repository contract."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def get_active_subscription(self, user_id: UUID) -> UserSubscription | None:
        """Return latest active and non-expired user subscription."""
        now = datetime.now(tz=UTC)
        stmt = (
            select(SubscriptionModel)
            .where(
                SubscriptionModel.user_id == user_id,
                SubscriptionModel.is_active.is_(True),
                SubscriptionModel.expires_at > now,
            )
            .order_by(SubscriptionModel.expires_at.desc())
            .limit(1)
        )
        model = await self._session.scalar(stmt)
        if model is None:
            return None
        return self._to_domain(model)

    async def create_subscription(
        self,
        user_id: UUID,
        plan_type: PlanType,
        duration_days: int,
    ) -> UserSubscription:
        """Create and return a new user subscription."""
        now = datetime.now(tz=UTC)
        model = SubscriptionModel(
            id=uuid4(),
            user_id=user_id,
            plan_type=self._to_model_plan_type(plan_type),
            started_at=now,
            expires_at=now + timedelta(days=duration_days),
            is_active=True,
        )
        self._session.add(model)
        await self._session.flush()
        return self._to_domain(model)

    async def revoke_subscription(self, subscription_id: UUID) -> None:
        """Deactivate an existing subscription if it exists."""
        model = await self._session.get(SubscriptionModel, subscription_id)
        if model is None:
            return
        model.is_active = False
        await self._session.flush()

    async def cancel_auto_renew(self, subscription_id: UUID) -> UserSubscription | None:
        """Disable auto-renew while leaving access active until expiry."""
        model = await self._session.get(SubscriptionModel, subscription_id)
        if model is None:
            return None
        model.auto_renew = False
        await self._session.flush()
        return self._to_domain(model)

    @staticmethod
    def _to_model_plan_type(plan_type: PlanType) -> PlanTypeEnum:
        return PlanTypeEnum(plan_type.value)

    @staticmethod
    def _to_domain(model: SubscriptionModel) -> UserSubscription:
        """Map SQLAlchemy model to domain subscription entity."""
        return UserSubscription(
            id=model.id,
            user_id=model.user_id,
            plan_type=PlanType(model.plan_type.value),
            started_at=model.started_at,
            expires_at=model.expires_at,
            is_active=model.is_active,
            auto_renew=model.auto_renew,
        )
