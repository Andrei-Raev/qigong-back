"""Business services for users."""

from dataclasses import dataclass
from uuid import UUID

from qigong_back.domain.features.users.entities import User
from qigong_back.domain.features.users.exceptions import UserNotFoundError
from qigong_back.domain.features.users.repositories import UserRepository
from qigong_back.domain.features.users.tokens import TokenService


@dataclass(frozen=True, slots=True)
class RegisterResult:
    """User and issued token returned after registration."""

    user: User
    access_token: str


class UserService:
    """User registration and profile use cases."""

    def __init__(self, repo: UserRepository, token_service: TokenService) -> None:
        """Initialize service with repository and token service."""
        self._repo = repo
        self._token_service = token_service

    async def register(self, device_token: UUID, name: str | None = None) -> RegisterResult:
        """Create or restore a user by device token and issue a fresh token."""
        user = await self._repo.get_by_device_token(device_token)
        if user is None:
            user = await self._repo.create(device_token=device_token, name=name)

        access_token = self._token_service.create_access_token(user.id)
        return RegisterResult(user=user, access_token=access_token)

    async def get_current_user(self, user_id: UUID) -> User:
        """Return existing user profile by id."""
        user = await self._repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError
        return user

    async def update_name(self, user_id: UUID, name: str) -> User:
        """Update user name for an existing user."""
        user = await self._repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError
        return await self._repo.update_name(user_id=user_id, name=name)
