"""Add bot_notifications outbox table.

Revision ID: 20260524_0013
Revises: 20260524_0012
Create Date: 2026-06-26 17:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260524_0013"
down_revision: str | None = "20260524_0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the bot notification outbox table and its enums."""
    notification_type_enum = postgresql.ENUM(
        "new_practice",
        "expiry_3d",
        "welcome",
        "broadcast",
        name="notification_type_enum",
        create_type=False,
    )
    notification_type_enum.create(op.get_bind(), checkfirst=True)

    notification_status_enum = postgresql.ENUM(
        "pending",
        "sent",
        name="notification_status_enum",
        create_type=False,
    )
    notification_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "bot_notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("type", notification_type_enum, nullable=False),
        sa.Column(
            "payload",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "status",
            notification_status_enum,
            nullable=False,
            server_default="pending",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_bot_notifications_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bot_notifications")),
    )
    op.create_index(
        op.f("ix_bot_notifications_user_id"),
        "bot_notifications",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_bot_notifications_status"),
        "bot_notifications",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    """Drop the bot notification outbox table and its enums."""
    op.drop_index(op.f("ix_bot_notifications_status"), table_name="bot_notifications")
    op.drop_index(op.f("ix_bot_notifications_user_id"), table_name="bot_notifications")
    op.drop_table("bot_notifications")
    postgresql.ENUM(name="notification_status_enum").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="notification_type_enum").drop(op.get_bind(), checkfirst=True)
