"""Add exercises.telegram_file_id and seed morning/evening course tags.

Revision ID: 20260524_0012
Revises: 20260524_0011
Create Date: 2026-06-26 16:00:00
"""

# ruff: noqa: RUF001

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260524_0012"
down_revision: str | None = "20260524_0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add cached Telegram file id to exercises and seed time-of-day tags."""
    op.add_column(
        "exercises",
        sa.Column("telegram_file_id", sa.String(length=255), nullable=True),
    )

    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            INSERT INTO course_tags (id, label, order_index, created_at, updated_at)
            VALUES
                ('morning', 'Утро', 4, NOW(), NOW()),
                ('evening', 'Вечер', 5, NOW(), NOW())
            ON CONFLICT (id) DO NOTHING
            """,
        ),
    )


def downgrade() -> None:
    """Remove the time-of-day tags and the cached Telegram file id column."""
    bind = op.get_bind()
    bind.execute(
        sa.text("DELETE FROM course_tags WHERE id IN ('morning', 'evening')"),
    )
    op.drop_column("exercises", "telegram_file_id")
