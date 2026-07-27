"""Admin subscription management."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from qigong_back.application.dependencies import (
    get_notification_service,
    get_subscription_service,
)
from qigong_back.domain.features.notifications.services import NotificationService
from qigong_back.domain.features.subscriptions.entities import PlanType
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.presentation.api.schemas.admin.subscriptions import (
    GrantSubscriptionRequest,
    GrantSubscriptionResponse,
)

router = APIRouter(prefix="/subscriptions")


@router.post("/grant", response_model=GrantSubscriptionResponse)
async def grant_subscription(
    body: GrantSubscriptionRequest,
    service: Annotated[SubscriptionService, Depends(get_subscription_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> GrantSubscriptionResponse:
    """Grant a paid subscription to a user and enqueue a welcome notification.

    The grant and the welcome enqueue commit in two independent sessions, so the
    welcome notification is best-effort (at-most-once): if the enqueue fails the
    grant still stands. Welcome delivery is non-critical, so this is acceptable
    rather than rolling back a successful grant.
    """
    plan_type = PlanType(body.plan_type)
    subscription = await service.grant_subscription(body.user_id, plan_type)
    await notifications.enqueue_welcome(subscription.user_id)
    return GrantSubscriptionResponse(
        subscription_id=subscription.id,
        user_id=subscription.user_id,
        plan_type=subscription.plan_type.value,
        expires_at=subscription.expires_at,
    )


@router.delete("/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_subscription(
    subscription_id: UUID,
    service: Annotated[SubscriptionService, Depends(get_subscription_service)],
) -> Response:
    """Revoke (deactivate) a subscription."""
    await service.revoke_subscription(subscription_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
