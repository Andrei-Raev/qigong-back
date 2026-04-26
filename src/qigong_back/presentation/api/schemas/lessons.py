"""Lesson API schemas."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict


class LessonResponse(BaseModel):
    """Lesson response returned by the public API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    order_index: int
    has_video: bool


class LessonVideoUrlResponse(BaseModel):
    """Temporary URL for lesson video playback."""

    model_config = ConfigDict(from_attributes=True)

    url: str
    expires_in: int
