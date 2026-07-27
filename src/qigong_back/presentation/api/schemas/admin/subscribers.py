"""Admin subscriber listing and broadcast schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class SubscriberItem(BaseModel):
    """A single active subscriber row."""

    user_id: UUID
    telegram_id: int | None
    username: str | None
    first_name: str | None
    plan_type: str
    expires_at: datetime


class SubscribersResponse(BaseModel):
    """Active subscribers with their count."""

    count: int
    items: list[SubscriberItem]


class BroadcastRequest(BaseModel):
    """Text to broadcast to every active subscriber."""

    text: str


class BroadcastResponse(BaseModel):
    """Number of broadcast notifications enqueued."""

    queued: int
