"""SQLAlchemy user repository."""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.users.entities import User
from qigong_back.domain.features.users.repositories import UserRepository
from qigong_back.infra.db.models.user import UserModel


class SqlAlchemyUserRepository(UserRepository):
    """SQLAlchemy implementation of the user repository contract."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def get_by_id(self, user_id: UUID) -> User | None:
        """Return a user by id if it exists."""
        model = await self._session.get(UserModel, user_id)
        if model is None:
            return None
        return self._to_domain(model)

    async def get_by_device_token(self, device_token: UUID) -> User | None:
        """Return a user by device token if it exists."""
        model = await self._session.scalar(
            select(UserModel).where(UserModel.device_token == device_token),
        )
        if model is None:
            return None
        return self._to_domain(model)

    async def create(self, device_token: UUID, name: str | None) -> User:
        """Create and return a new user."""
        model = UserModel(id=uuid4(), device_token=device_token, name=name)
        self._session.add(model)
        await self._session.flush()
        return self._to_domain(model)

    async def update_name(self, user_id: UUID, name: str) -> User:
        """Update user name and return updated user."""
        model = await self._session.get(UserModel, user_id)
        if model is None:
            msg = "User must exist before updating name."
            raise ValueError(msg)
        model.name = name
        await self._session.flush()
        return self._to_domain(model)

    @staticmethod
    def _to_domain(model: UserModel) -> User:
        """Map SQLAlchemy user model to domain entity."""
        return User(
            id=model.id,
            device_token=model.device_token,
            name=model.name,
            created_at=model.created_at,
        )
