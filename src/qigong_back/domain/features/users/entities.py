"""User domain entities."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class User:
    """User profile linked to a client device token."""

    id: UUID
    device_token: UUID
    name: str | None
    created_at: datetime
