"""Unified media API schemas."""

from pydantic import BaseModel, ConfigDict


class MediaUrlResponse(BaseModel):
    """Temporary URL for any supported media resource."""

    model_config = ConfigDict(from_attributes=True)

    url: str
    expires_in: int
