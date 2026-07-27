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

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        """Return a user by Telegram id if it exists."""

    async def create(self, device_token: UUID, name: str | None) -> User:
        """Create and return a new user."""

    async def create_telegram_user(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
    ) -> User:
        """Create and return a new user identified by a Telegram id."""

    async def update_telegram_profile(
        self,
        user_id: UUID,
        username: str | None,
        first_name: str | None,
    ) -> User:
        """Refresh stored Telegram username and first name."""

    async def update_name(self, user_id: UUID, name: str) -> User:
        """Update user name and return updated user."""

    async def set_consent_accepted(self, user_id: UUID) -> User:
        """Stamp the 152-ФЗ consent timestamp and return the updated user."""
