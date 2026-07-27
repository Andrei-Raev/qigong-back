"""Intro video content model (read-only singleton, Directus-owned, ``cms``)."""

from uuid import UUID

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import CmsBase

# Fixed primary key for the single intro-video row (Directus singleton id).
INTRO_VIDEO_ID = "intro"


class IntroVideoModel(CmsBase):
    """Singleton intro teaser video: a file reference + cached Telegram id.

    ``video`` is a UUID file reference into ``directus_files``.
    ``telegram_file_id`` is the one column the backend writes (bot cache).
    """

    __tablename__ = "intro_video"

    id: Mapped[str] = mapped_column(String(16), primary_key=True, default=INTRO_VIDEO_ID)
    video: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    telegram_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
