"""Storage contracts for the legal documents feature."""

from typing import Protocol


class LegalDocumentUrlSigner(Protocol):
    """Contract for creating legal document access URLs."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Create a temporary URL for reading an object."""
