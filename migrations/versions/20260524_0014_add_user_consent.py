"""Add consent_accepted_at to users.

Revision ID: 20260524_0014
Revises: 20260524_0013
Create Date: 2026-06-27 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260524_0014"
down_revision: str | None = "20260524_0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the nullable 152-ФЗ consent timestamp column to users."""
    op.add_column(
        "users",
        sa.Column("consent_accepted_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    """Drop the consent timestamp column."""
    op.drop_column("users", "consent_accepted_at")
