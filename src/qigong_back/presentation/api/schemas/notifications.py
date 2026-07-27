"""Bot notification (X-Bot-Key) API schemas."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel


class PendingNotificationResponse(BaseModel):
    """A pending notification the bot should deliver."""

    id: UUID
    telegram_id: int
    type: str
    payload: dict[str, Any]


class AcknowledgeNotificationsRequest(BaseModel):
    """Ids of notifications the bot has delivered."""

    ids: list[UUID]
