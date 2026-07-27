"""Add auto_renew flag to subscriptions.

Revision ID: 20260524_0009
Revises: 20260524_0008
Create Date: 2026-06-26 13:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260524_0009"
down_revision: str | None = "20260524_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add ``auto_renew`` column defaulting to true for existing rows."""
    op.add_column(
        "subscriptions",
        sa.Column(
            "auto_renew",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade() -> None:
    """Drop the ``auto_renew`` column."""
    op.drop_column("subscriptions", "auto_renew")
