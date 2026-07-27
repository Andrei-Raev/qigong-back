"""S3 object key helpers for uploads."""

from uuid import uuid4


def video_key(course_id: str, exercise_id: str) -> str:
    """Return a unique object key for an exercise video upload."""
    return f"videos/courses/{course_id}/exercises/{exercise_id}/{uuid4()}.mp4"


def course_image_key(course_id: str) -> str:
    """Return a unique object key for a course preview image upload."""
    return f"images/courses/{course_id}/{uuid4()}.jpg"


def article_image_key(article_id: str) -> str:
    """Return a unique object key for an article image upload."""
    return f"images/articles/{article_id}/{uuid4()}.jpg"


def content_block_image_key(block_id: str) -> str:
    """Return a unique object key for a content block image upload."""
    return f"images/content-blocks/{block_id}/{uuid4()}.jpg"


def legal_document_key(document_key: str) -> str:
    """Return a unique object key for a legal document PDF upload."""
    return f"documents/{document_key}/{uuid4()}.pdf"


def intro_video_key() -> str:
    """Return a unique object key for the intro teaser video upload."""
    return f"videos/intro/{uuid4()}.mp4"
