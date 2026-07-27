"""Course tag content model (read-only, Directus-owned, schema ``cms``)."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import CmsBase


class CourseTagModel(CmsBase):
    """Course grouping tag managed in Directus."""

    __tablename__ = "course_tags"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
