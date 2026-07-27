"""Media domain entities."""

from dataclasses import dataclass
from enum import StrEnum


class MediaResourceType(StrEnum):
    """Supported media resource types for presigned GET URLs."""

    ARTICLE_IMAGE = "article_image"
    COURSE_PREVIEW = "course_preview"
    EXERCISE_VIDEO = "exercise_video"
    CONTENT_BLOCK_IMAGE = "content_block_image"
    LEGAL_DOCUMENT = "legal_document"
    INTRO_VIDEO = "intro_video"


@dataclass(frozen=True, slots=True)
class MediaUrl:
    """Presigned URL for any supported media resource."""

    url: str
    expires_in: int
