"""Exercise database model."""

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from qigong_back.infra.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from qigong_back.infra.db.models.course import CourseModel


class ExerciseModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted exercise belonging to a course."""

    __tablename__ = "exercises"

    course_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    repetitions: Mapped[str] = mapped_column(String(255), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    video_object_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    course: Mapped["CourseModel"] = relationship(back_populates="exercises")  # noqa: UP037
