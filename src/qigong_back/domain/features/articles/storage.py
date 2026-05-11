"""Storage contracts for the article feature."""

from typing import Protocol


class ArticleImageUrlSigner(Protocol):
    """Contract for creating article image access URLs."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Create a temporary URL for reading an object."""
