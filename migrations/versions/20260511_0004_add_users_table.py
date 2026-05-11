"""Add users table.

Revision ID: 20260511_0004
Revises: 20260511_0003
Create Date: 2026-05-11 14:20:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260511_0004"
down_revision: str | None = "20260511_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema by adding users table."""
    op.create_table(
        "users",
        sa.Column("device_token", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("device_token", name="uq_users_device_token"),
    )
    op.create_index(op.f("ix_users_device_token"), "users", ["device_token"], unique=False)


def downgrade() -> None:
    """Downgrade database schema by dropping users table."""
    op.drop_index(op.f("ix_users_device_token"), table_name="users")
    op.drop_table("users")
