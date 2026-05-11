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


class UserProfileResponse(BaseModel):
    """Current user profile."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str | None
    created_at: datetime


class UpdateProfileRequest(BaseModel):
    """Update profile payload."""

    name: str = Field(min_length=1, max_length=100)
