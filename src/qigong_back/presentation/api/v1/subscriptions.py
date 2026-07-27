"""Subscription endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from qigong_back.application.dependencies import get_subscription_service
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.presentation.api.schemas.subscriptions import (
    SubscriptionPlanResponse,
    SubscriptionPlansResponse,
)

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


@router.get("/plans", response_model=SubscriptionPlansResponse)
async def list_subscription_plans(
    service: Annotated[SubscriptionService, Depends(get_subscription_service)],
) -> SubscriptionPlansResponse:
    """Return all active subscription plans and rollout metadata."""
    plans = [
        SubscriptionPlanResponse(
            plan_type=plan.plan_type.value,
            name=plan.name,
            price_rub=plan.price_rub,
            duration_days=plan.duration_days,
        )
        for plan in service.list_active_plans()
    ]
    return SubscriptionPlansResponse(all_free_mode=service.all_free_mode, plans=plans)
