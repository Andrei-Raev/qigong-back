"""Exercise content model (read-only, Directus-owned, schema ``cms``)."""

from uuid import UUID

from sqlalchemy import Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import CmsBase, UUIDPrimaryKeyMixin


class ExerciseModel(UUIDPrimaryKeyMixin, CmsBase):
    """An exercise belonging to a course, managed in Directus.

    ``course`` is the Directus M2O column (parent course id) and ``video`` is a
    UUID file reference into ``directus_files``. ``telegram_file_id`` is the one
    content column the backend writes (the bot caches it after first send).
    """

    __tablename__ = "exercises"

    course: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    repetitions: Mapped[str] = mapped_column(String(255), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    video: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    telegram_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
