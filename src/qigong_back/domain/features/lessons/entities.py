"""Lesson domain entities."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Lesson:
    """Lesson available for practice."""

    id: UUID
    title: str
    description: str | None
    order_index: int
    video_object_key: str | None = None

    @property
    def has_video(self) -> bool:
        """Return whether the lesson has an attached video."""
        return self.video_object_key is not None


@dataclass(frozen=True, slots=True)
class LessonVideoUrl:
    """Presigned URL for lesson video playback."""

    url: str
    expires_in: int
