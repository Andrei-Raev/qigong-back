"""Storage contracts for the intro video feature."""

from typing import Protocol


class IntroVideoUrlSigner(Protocol):
    """Contract for creating intro video access URLs."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Create a temporary URL for reading an object."""
