"""Content block API schemas."""

from typing import Any

from pydantic import BaseModel, ConfigDict


class ContentBlockResponse(BaseModel):
    """Public content block response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    payload: dict[str, Any]
