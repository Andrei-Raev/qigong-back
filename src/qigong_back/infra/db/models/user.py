"""User database model."""

from uuid import UUID

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from qigong_back.infra.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class UserModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted anonymous user profile."""

    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("device_token", name="uq_users_device_token"),)

    device_token: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, index=True)
    name: Mapped[str | None] = mapped_column(String(100), nullable=True)
