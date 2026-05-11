"""Repository contracts for users."""

from typing import Protocol
from uuid import UUID

from qigong_back.domain.features.users.entities import User


class UserRepository(Protocol):
    """Storage contract for user profiles."""

    async def get_by_id(self, user_id: UUID) -> User | None:
        """Return a user by id if it exists."""

    async def get_by_device_token(self, device_token: UUID) -> User | None:
        """Return a user by device token if it exists."""

    async def create(self, device_token: UUID, name: str | None) -> User:
        """Create and return a new user."""

    async def update_name(self, user_id: UUID, name: str) -> User:
        """Update user name and return updated user."""
