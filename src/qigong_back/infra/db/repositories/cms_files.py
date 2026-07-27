"""Resolve a Directus file reference (UUID) into an object storage key."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.infra.db.models.directus_file import DirectusFileModel


class DirectusFileKeyResolver:
    """Map a ``directus_files`` row id to its object key in the bucket.

    The object key is ``storage_root`` (the prefix Directus uploads under, e.g.
    ``directus/``) concatenated with the file's ``filename_disk``. Returns
    ``None`` when the reference is unset or the file row/name is missing, which
    callers translate into the appropriate "not found" domain error.
    """

    def __init__(self, session: AsyncSession, storage_root: str) -> None:
        """Initialize with a session and the Directus storage-root prefix."""
        self._session = session
        self._storage_root = storage_root

    async def resolve(self, file_id: UUID | None) -> str | None:
        """Return the full object key for a file reference, or ``None``."""
        if file_id is None:
            return None
        filename_disk = await self._session.scalar(
            select(DirectusFileModel.filename_disk).where(DirectusFileModel.id == file_id),
        )
        if not filename_disk:
            return None
        return f"{self._storage_root}{filename_disk}"
