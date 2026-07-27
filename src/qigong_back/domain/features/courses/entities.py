"""Course and exercise domain entities."""

from dataclasses import dataclass
from uuid import UUID

from qigong_back.domain.features.course_tags.entities import CourseTag


@dataclass(frozen=True, slots=True)
class Course:
    """Course composed of exercises performed sequentially.

    ``preview_image_key`` is the resolved object key for the preview image
    (``None`` when unset), produced by the repository from the Directus file
    reference.
    """

    id: UUID
    title: str
    description: str
    for_whom: str
    how_to_practice: str
    is_free: bool
    preview_image_key: str | None
    exercise_count: int
    tag: CourseTag
    order_index: int = 0

    @property
    def has_preview(self) -> bool:
        """Return whether the course has an attached preview image."""
        return self.preview_image_key is not None


@dataclass(frozen=True, slots=True)
class Exercise:
    """Single exercise that belongs to a course.

    ``video_object_key`` is the resolved object key for the video (``None`` when
    unset), produced by the repository from the Directus file reference.
    """

    id: UUID
    course_id: UUID
    title: str
    description: str
    repetitions: str
    order_index: int
    video_object_key: str | None = None
    telegram_file_id: str | None = None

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
