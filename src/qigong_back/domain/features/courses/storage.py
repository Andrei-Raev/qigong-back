"""Storage contracts for the course feature."""

from typing import Protocol


class VideoUrlSigner(Protocol):
    """Contract for creating exercise video access URLs."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Create a temporary URL for reading an object."""


class ImageUrlSigner(Protocol):
    """Contract for creating course preview image access URLs."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Create a temporary URL for reading an object."""
