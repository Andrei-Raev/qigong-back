"""Course and exercise domain entities."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Course:
    """Course composed of exercises performed sequentially."""

    id: UUID
    title: str
    description: str
    for_whom: str
    how_to_practice: str
    is_free: bool
    preview_image_key: str | None
    exercise_count: int

    @property
    def has_preview(self) -> bool:
        """Return whether the course has an attached preview image."""
        return self.preview_image_key is not None


@dataclass(frozen=True, slots=True)
class Exercise:
    """Single exercise that belongs to a course."""

    id: UUID
    course_id: UUID
    title: str
    description: str
    repetitions: str
    order_index: int
    video_object_key: str | None = None

    @property
    def has_video(self) -> bool:
        """Return whether the exercise has an attached video."""
        return self.video_object_key is not None


@dataclass(frozen=True, slots=True)
class ExerciseVideoUrl:
    """Presigned URL for exercise video playback."""

    url: str
    expires_in: int


@dataclass(frozen=True, slots=True)
class CoursePreviewUrl:
    """Presigned URL for course preview image."""

    url: str
    expires_in: int
