"""User domain entities."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class User:
    """User profile linked to a client device token or a Telegram identity."""

    id: UUID
    device_token: UUID | None
    name: str | None
    created_at: datetime
    telegram_id: int | None = None
    username: str | None = None
    first_name: str | None = None
    consent_accepted_at: datetime | None = None
