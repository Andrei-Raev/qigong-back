"""Read-only mapping of Directus' ``directus_files`` table (schema ``cms``).

Directus owns this table; the backend only reads it to resolve a content row's
file reference (a UUID foreign key) into the object key stored in MinIO. The
object key is ``STORAGE_S3_ROOT`` + ``filename_disk`` (see
``DirectusFileKeyResolver``). Only the columns the backend needs are mapped.
"""

from uuid import UUID

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import CmsBase


class DirectusFileModel(CmsBase):
    """A file uploaded through Directus, stored in object storage."""

    __tablename__ = "directus_files"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    filename_disk: Mapped[str | None] = mapped_column(String, nullable=True)
