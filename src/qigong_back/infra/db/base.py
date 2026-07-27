"""SQLAlchemy declarative base and shared model mixins."""

import enum
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, MetaData
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def enum_values(enum_cls: type[enum.Enum]) -> list[str]:
    """``values_callable`` for ``SAEnum`` columns: persist enum *values*.

    Without this, SQLAlchemy persists enum member *names* (e.g. ``BOT_MONTHLY``)
    while the PostgreSQL enum labels are the lowercase *values* (``bot_monthly``),
    causing ``InvalidTextRepresentation`` on insert. Every native-enum column must
    pass ``values_callable=enum_values`` so reads/writes use the DB labels.
    """
    return [str(member.value) for member in enum_cls]


NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class AppBase(DeclarativeBase):
    """Base for Alembic-managed runtime tables (schema ``app``).

    These tables (users, subscriptions, bot notifications) are owned by the
    backend: their DDL is created and migrated by Alembic. ``AppBase.metadata``
    is the Alembic autogenerate target.
    """

    metadata = MetaData(naming_convention=NAMING_CONVENTION, schema="app")


class CmsBase(DeclarativeBase):
    """Base for read-only content tables owned by Directus (schema ``cms``).

    Directus owns the DDL of the content collections and of ``directus_files``.
    The backend only *reads* these tables, so models on this base are mapped for
    querying and must never be created or migrated by Alembic — ``CmsBase`` is
    deliberately NOT part of the Alembic target metadata.
    """

    metadata = MetaData(naming_convention=NAMING_CONVENTION, schema="cms")


class UUIDPrimaryKeyMixin:
    """Mixin that adds a UUID primary key."""

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )


class TimestampMixin:
    """Mixin that adds creation and update timestamps."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
