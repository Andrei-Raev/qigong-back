"""Course content model (read-only, Directus-owned, schema ``cms``)."""

from uuid import UUID

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import CmsBase, UUIDPrimaryKeyMixin


class CourseModel(UUIDPrimaryKeyMixin, CmsBase):
    """A course managed in Directus.

    ``preview_image`` and ``tag`` are the Directus column names: a UUID file
    reference into ``directus_files`` and the course-tag string id. The backend
    only reads them (joins are made explicitly in the repository); Directus owns
    inserts and updates.
    """

    __tablename__ = "courses"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    for_whom: Mapped[str] = mapped_column(Text, nullable=False)
    how_to_practice: Mapped[str] = mapped_column(Text, nullable=False)
    is_free: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    preview_image: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    tag: Mapped[str] = mapped_column(String(64), nullable=False)
