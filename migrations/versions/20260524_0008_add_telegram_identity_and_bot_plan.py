"""Add Telegram identity to users and the bot_monthly plan type.

Revision ID: 20260524_0008
Revises: 20260524_0007
Create Date: 2026-06-14 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260524_0008"
down_revision: str | None = "20260524_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add Telegram identity columns and the bot_monthly enum value."""
    op.alter_column(
        "users",
        "device_token",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=True,
    )
    op.add_column("users", sa.Column("telegram_id", sa.BigInteger(), nullable=True))
    op.add_column("users", sa.Column("username", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("first_name", sa.String(length=255), nullable=True))
    op.create_index(op.f("ix_users_telegram_id"), "users", ["telegram_id"], unique=False)
    op.create_unique_constraint("uq_users_telegram_id", "users", ["telegram_id"])

    op.execute("ALTER TYPE plan_type_enum ADD VALUE IF NOT EXISTS 'bot_monthly'")


def downgrade() -> None:
    """Drop Telegram identity columns.

    The ``bot_monthly`` value is left on ``plan_type_enum`` because PostgreSQL
    cannot drop an enum value without recreating the type.
    """
    op.drop_constraint("uq_users_telegram_id", "users", type_="unique")
    op.drop_index(op.f("ix_users_telegram_id"), table_name="users")
    op.drop_column("users", "first_name")
    op.drop_column("users", "username")
    op.drop_column("users", "telegram_id")
    op.alter_column(
        "users",
        "device_token",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=False,
    )
