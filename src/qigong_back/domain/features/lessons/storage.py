"""Storage contracts for the lesson feature."""

from typing import Protocol


class LessonVideoUrlSigner(Protocol):
    """Contract for creating lesson video access URLs."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Create a temporary URL for reading an object."""
