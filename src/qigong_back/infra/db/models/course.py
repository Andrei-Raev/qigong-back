"""Course database model."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from qigong_back.infra.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from qigong_back.infra.db.models.exercise import ExerciseModel


class CourseModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted course."""

    __tablename__ = "courses"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    for_whom: Mapped[str] = mapped_column(Text, nullable=False)
    how_to_practice: Mapped[str] = mapped_column(Text, nullable=False)
    is_free: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    preview_image_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)

    exercises: Mapped[list["ExerciseModel"]] = relationship(  # noqa: UP037
        back_populates="course",
        order_by="ExerciseModel.order_index",
        cascade="all, delete-orphan",
    )
