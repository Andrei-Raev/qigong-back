"""Lesson database model."""

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class LessonModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted lesson."""

    __tablename__ = "lessons"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    video_object_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
