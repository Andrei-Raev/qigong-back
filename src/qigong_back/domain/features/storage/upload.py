"""Presigned upload URL contract."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class PresignedUploadUrl:
    """Client upload target for direct PUT to object storage."""

    upload_url: str
    object_key: str
    expires_in: int


class UploadUrlSigner(Protocol):
    """Creates presigned PUT URLs for client-side uploads."""

    async def create_presigned_put_url(
        self,
        object_key: str,
        content_type: str,
        expires_in: int,
    ) -> str:
        """Return a temporary URL for uploading an object via HTTP PUT."""
