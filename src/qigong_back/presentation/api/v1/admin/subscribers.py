"""Admin subscriber listing and broadcast endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from qigong_back.application.dependencies import get_notification_service
from qigong_back.domain.features.notifications.services import NotificationService
from qigong_back.presentation.api.schemas.admin.subscribers import (
    BroadcastRequest,
    BroadcastResponse,
    SubscriberItem,
    SubscribersResponse,
)

router = APIRouter()


@router.get("/subscribers", response_model=SubscribersResponse)
async def list_subscribers(
    service: Annotated[NotificationService, Depends(get_notification_service)],
    active: Annotated[bool, Query()] = True,  # noqa: ARG001
) -> SubscribersResponse:
    """Return all users with a currently-valid subscription and their count."""
    subscribers = await service.list_active_subscribers()
    items = [
        SubscriberItem(
            user_id=subscriber.user_id,
            telegram_id=subscriber.telegram_id,
            username=subscriber.username,
            first_name=subscriber.first_name,
            plan_type=subscriber.plan_type,
            expires_at=subscriber.expires_at,
        )
        for subscriber in subscribers
    ]
    return SubscribersResponse(count=len(items), items=items)


@router.post("/broadcast", response_model=BroadcastResponse)
async def broadcast(
    body: BroadcastRequest,
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> BroadcastResponse:
    """Enqueue a broadcast notification for every active subscriber."""
    queued = await service.enqueue_broadcast(body.text)
    return BroadcastResponse(queued=queued)
