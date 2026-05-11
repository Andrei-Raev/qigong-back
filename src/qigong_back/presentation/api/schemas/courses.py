"""Course and exercise API schemas."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CourseResponse(BaseModel):
    """Course response returned by the public API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    for_whom: str
    how_to_practice: str
    is_free: bool
    has_preview: bool
    exercise_count: int


class ExerciseResponse(BaseModel):
    """Exercise response returned by the public API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    course_id: UUID
    title: str
    description: str
    repetitions: str
    order_index: int
    has_video: bool


class VideoUrlResponse(BaseModel):
    """Temporary URL for exercise video playback."""

    model_config = ConfigDict(from_attributes=True)

    url: str
    expires_in: int


class PreviewUrlResponse(BaseModel):
    """Temporary URL for course preview image."""

    model_config = ConfigDict(from_attributes=True)

    url: str
    expires_in: int
