"""Content block model (read-only, Directus-owned, schema ``cms``).

The legacy ``content_block_media`` table is gone: the optional image is now a
UUID file reference (``image``) directly on the content block, folded in during
the Directus migration.
"""

from uuid import UUID

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import CmsBase


class ContentBlockModel(CmsBase):
    """A CMS content block with a stable string id and JSON payload."""

    __tablename__ = "content_blocks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    image: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
