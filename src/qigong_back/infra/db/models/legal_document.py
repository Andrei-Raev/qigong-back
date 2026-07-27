"""Legal document content model (read-only, Directus-owned, schema ``cms``)."""

from uuid import UUID

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import CmsBase


class LegalDocumentModel(CmsBase):
    """A legal PDF managed in Directus, keyed by a stable string id.

    ``document`` is a UUID file reference into ``directus_files``.
    """

    __tablename__ = "legal_documents"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    document: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
