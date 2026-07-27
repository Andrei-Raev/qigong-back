"""Article content model (read-only, Directus-owned, schema ``cms``).

``article_type`` is a Directus dropdown stored as a plain varchar (Directus does
not create PostgreSQL ENUM types); the domain ``ArticleType`` enum validates the
value when mapping to the entity.
"""

from uuid import UUID

from sqlalchemy import Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import CmsBase, UUIDPrimaryKeyMixin


class ArticleModel(UUIDPrimaryKeyMixin, CmsBase):
    """A standalone article managed in Directus."""

    __tablename__ = "articles"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    article_type: Mapped[str] = mapped_column(String(64), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    image: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
