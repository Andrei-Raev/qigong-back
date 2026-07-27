"""User API schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RegisterRequest(BaseModel):
    """Anonymous registration payload."""

    device_token: UUID
    name: str | None = None


class RegisterResponse(BaseModel):
    """Anonymous registration response."""

    user_id: UUID
    access_token: str
    name: str | None


class TelegramAuthRequest(BaseModel):
    """Telegram identity asserted by the trusted bot service."""

    telegram_id: int = Field(gt=0)
    username: str | None = Field(default=None, max_length=255)
    first_name: str | None = Field(default=None, max_length=255)


class TelegramAuthResponse(BaseModel):
    """Access token issued for a Telegram-identified user."""

    user_id: UUID
    access_token: str


class UserProfileResponse(BaseModel):
    """Current user profile."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str | None
    created_at: datetime
    consent_accepted_at: datetime | None = None


class UpdateProfileRequest(BaseModel):
    """Update profile payload."""

    name: str = Field(min_length=1, max_length=100)
