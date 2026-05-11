"""Article database model."""

import enum

from sqlalchemy import Enum as SAEnum
from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ArticleTypeEnum(enum.StrEnum):
    """Persisted article type."""

    HOW_TO_PRACTICE = "how_to_practice"
    WHAT_YOU_NEED = "what_you_need"
    ABOUT_TRAINER = "about_trainer"


class ArticleModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted article."""

    __tablename__ = "articles"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    article_type: Mapped[ArticleTypeEnum] = mapped_column(
        SAEnum(ArticleTypeEnum, name="article_type_enum"),
        nullable=False,
        index=True,
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    image_object_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
