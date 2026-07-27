"""Storage contracts for the content blocks feature."""

from typing import Protocol


class ContentBlockImageUrlSigner(Protocol):
    """Contract for creating content block image access URLs."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Create a temporary URL for reading an object."""
