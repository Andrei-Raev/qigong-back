"""Subscription API schemas."""

from datetime import datetime

from pydantic import BaseModel


class SubscriptionPlanResponse(BaseModel):
    """Plan visible to users in the subscriptions catalog."""

    plan_type: str
    name: str
    price_rub: int
    duration_days: int


class SubscriptionPlansResponse(BaseModel):
    """Plans payload including monetization rollout flag."""

    all_free_mode: bool
    plans: list[SubscriptionPlanResponse]


class UserSubscriptionResponse(BaseModel):
    """Current user subscription details."""

    plan_type: str
    started_at: datetime
    expires_at: datetime
    is_valid: bool
    auto_renew: bool


class NoSubscriptionResponse(BaseModel):
    """Response returned when user has no active subscription."""

    has_subscription: bool = False
    all_free_mode: bool
