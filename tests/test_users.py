"""User endpoint tests."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import get_token_service, get_user_service
from qigong_back.domain.features.users.entities import User
from qigong_back.domain.features.users.exceptions import InvalidTokenError
from qigong_back.domain.features.users.services import UserService
from qigong_back.presentation.api.dependencies.bot_auth import require_bot

USER_ID = UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")
DEVICE_TOKEN = UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee")
TELEGRAM_ID = 123456789


class FakeUserRepository:
    """In-memory user repository for API tests."""

    def __init__(self, users: list[User] | None = None) -> None:
        """Initialize repository with optional user list."""
        self._users = {user.id: user for user in users or []}

    async def get_by_id(self, user_id: UUID) -> User | None:
        """Return a user by id."""
        return self._users.get(user_id)

    async def get_by_device_token(self, device_token: UUID) -> User | None:
        """Return a user by device token."""
        for user in self._users.values():
            if user.device_token == device_token:
                return user
        return None

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        """Return a user by Telegram id."""
        for user in self._users.values():
            if user.telegram_id == telegram_id:
                return user
        return None

    async def create(self, device_token: UUID, name: str | None) -> User:
        """Create and return a new user."""
        user = User(
            id=uuid4(),
            device_token=device_token,
            name=name,
            created_at=datetime.now(tz=UTC),
        )
        self._users[user.id] = user
        return user

    async def create_telegram_user(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
    ) -> User:
        """Create and return a new Telegram user."""
        user = User(
            id=uuid4(),
            device_token=None,
            name=first_name,
            created_at=datetime.now(tz=UTC),
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
        )
        self._users[user.id] = user
        return user

    async def update_telegram_profile(
        self,
        user_id: UUID,
        username: str | None,
        first_name: str | None,
    ) -> User:
        """Refresh stored Telegram username and first name."""
        user = self._users[user_id]
        updated_user = User(
            id=user.id,
            device_token=user.device_token,
            name=user.name,
            created_at=user.created_at,
            telegram_id=user.telegram_id,
            username=username,
            first_name=first_name,
        )
        self._users[user_id] = updated_user
        return updated_user

    async def update_name(self, user_id: UUID, name: str) -> User:
        """Update user name and return the updated user."""
        user = self._users[user_id]
        updated_user = User(
            id=user.id,
            device_token=user.device_token,
            name=name,
            created_at=user.created_at,
            telegram_id=user.telegram_id,
            username=user.username,
            first_name=user.first_name,
            consent_accepted_at=user.consent_accepted_at,
        )
        self._users[user_id] = updated_user
        return updated_user

    async def set_consent_accepted(self, user_id: UUID) -> User:
        """Stamp the consent timestamp and return the updated user."""
        user = self._users[user_id]
        updated_user = User(
            id=user.id,
            device_token=user.device_token,
            name=user.name,
            created_at=user.created_at,
            telegram_id=user.telegram_id,
            username=user.username,
            first_name=user.first_name,
            consent_accepted_at=datetime.now(tz=UTC),
        )
        self._users[user_id] = updated_user
        return updated_user


class FakeTokenService:
    """Deterministic token service for API tests."""

    def create_access_token(self, user_id: UUID) -> str:
        """Return a deterministic token."""
        return f"token-{user_id}"

    def verify_access_token(self, token: str) -> UUID:
        """Decode deterministic token into user id."""
        if not token.startswith("token-"):
            raise InvalidTokenError
        return UUID(token.removeprefix("token-"))


def _make_user(
    *,
    user_id: UUID = USER_ID,
    device_token: UUID = DEVICE_TOKEN,
    name: str | None = None,
) -> User:
    """Build a user entity for tests."""
    return User(
        id=user_id,
        device_token=device_token,
        name=name,
        created_at=datetime.now(tz=UTC),
    )


def _override_service(users: list[User] | None = None) -> UserService:
    """Build user service with in-memory dependencies."""
    return UserService(repo=FakeUserRepository(users), token_service=FakeTokenService())


async def test_register_returns_access_token(app: FastAPI, client: AsyncClient) -> None:
    """Register endpoint should issue token for a new device."""
    app.dependency_overrides[get_user_service] = lambda: _override_service([])

    response = await client.post(
        "/api/v1/users/register",
        json={"device_token": str(DEVICE_TOKEN), "name": "Andrey"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["user_id"]
    assert body["name"] == "Andrey"
    assert body["access_token"].startswith("token-")


async def test_register_is_idempotent_for_same_device(app: FastAPI, client: AsyncClient) -> None:
    """Register endpoint should return same user id for same device token."""
    existing_user = _make_user(name="Existing")
    app.dependency_overrides[get_user_service] = lambda: _override_service([existing_user])

    response = await client.post(
        "/api/v1/users/register",
        json={"device_token": str(DEVICE_TOKEN), "name": "Different"},
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == str(USER_ID)


async def test_get_me_without_token_returns_401(app: FastAPI, client: AsyncClient) -> None:
    """Profile endpoint should require bearer token."""
    app.dependency_overrides[get_user_service] = lambda: _override_service([_make_user()])
    app.dependency_overrides[get_token_service] = lambda: FakeTokenService()

    response = await client.get("/api/v1/users/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


async def test_get_me_with_valid_token_returns_profile(app: FastAPI, client: AsyncClient) -> None:
    """Profile endpoint should return authenticated user profile."""
    user = _make_user(name="Andrey")
    app.dependency_overrides[get_user_service] = lambda: _override_service([user])
    app.dependency_overrides[get_token_service] = lambda: FakeTokenService()

    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer token-{USER_ID}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(USER_ID)
    assert body["name"] == "Andrey"
    assert "created_at" in body


async def test_patch_me_updates_name(app: FastAPI, client: AsyncClient) -> None:
    """Patch endpoint should update current user name."""
    user = _make_user(name="Old Name")
    app.dependency_overrides[get_user_service] = lambda: _override_service([user])
    app.dependency_overrides[get_token_service] = lambda: FakeTokenService()

    response = await client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer token-{USER_ID}"},
        json={"name": "New Name"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "New Name"


async def test_get_me_exposes_consent_field(app: FastAPI, client: AsyncClient) -> None:
    """Profile should carry the consent timestamp field (null before consent)."""
    user = _make_user(name="Andrey")
    app.dependency_overrides[get_user_service] = lambda: _override_service([user])
    app.dependency_overrides[get_token_service] = lambda: FakeTokenService()

    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer token-{USER_ID}"},
    )

    assert response.status_code == 200
    assert response.json()["consent_accepted_at"] is None


async def test_accept_consent_stamps_timestamp(app: FastAPI, client: AsyncClient) -> None:
    """Accepting consent should record a timestamp and be idempotent."""
    user = _make_user(name="Andrey")
    service = _override_service([user])
    app.dependency_overrides[get_user_service] = lambda: service
    app.dependency_overrides[get_token_service] = lambda: FakeTokenService()

    first = await client.post(
        "/api/v1/users/me/consent",
        headers={"Authorization": f"Bearer token-{USER_ID}"},
    )
    assert first.status_code == 200
    stamped = first.json()["consent_accepted_at"]
    assert stamped is not None

    second = await client.post(
        "/api/v1/users/me/consent",
        headers={"Authorization": f"Bearer token-{USER_ID}"},
    )
    assert second.status_code == 200
    assert second.json()["consent_accepted_at"] == stamped


def _make_telegram_user(*, user_id: UUID = USER_ID, username: str | None = "neo") -> User:
    """Build a Telegram user entity for tests."""
    return User(
        id=user_id,
        device_token=None,
        name="Andrey",
        created_at=datetime.now(tz=UTC),
        telegram_id=TELEGRAM_ID,
        username=username,
        first_name="Andrey",
    )


async def test_telegram_auth_returns_token(app: FastAPI, client: AsyncClient) -> None:
    """Telegram auth should issue a token for a new Telegram user."""
    app.dependency_overrides[get_user_service] = lambda: _override_service([])
    app.dependency_overrides[require_bot] = lambda: None

    response = await client.post(
        "/api/v1/auth/telegram",
        json={"telegram_id": TELEGRAM_ID, "username": "neo", "first_name": "Andrey"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["user_id"]
    assert body["access_token"].startswith("token-")


async def test_telegram_auth_requires_bot_key(app: FastAPI, client: AsyncClient) -> None:
    """Telegram auth should reject requests without a valid bot service key."""
    app.dependency_overrides[get_user_service] = lambda: _override_service([])

    response = await client.post(
        "/api/v1/auth/telegram",
        json={"telegram_id": TELEGRAM_ID, "first_name": "Andrey"},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing bot service key"}


async def test_telegram_auth_is_idempotent(app: FastAPI, client: AsyncClient) -> None:
    """Telegram auth should return the same user id for a returning Telegram id."""
    app.dependency_overrides[get_user_service] = lambda: _override_service([_make_telegram_user()])
    app.dependency_overrides[require_bot] = lambda: None

    response = await client.post(
        "/api/v1/auth/telegram",
        json={"telegram_id": TELEGRAM_ID, "username": "renamed", "first_name": "Andrey"},
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == str(USER_ID)
