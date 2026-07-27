"""Admin subscription schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class GrantSubscriptionRequest(BaseModel):
    """Grant a paid subscription to a user."""

    user_id: UUID
    plan_type: Literal["promo_monthly", "standard_monthly", "bot_monthly"]


class GrantSubscriptionResponse(BaseModel):
    """Result of granting a subscription."""

    subscription_id: UUID
    user_id: UUID
    plan_type: str
    expires_at: datetime
