"""Add legal_documents and intro_video tables.

Revision ID: 20260524_0011
Revises: 20260524_0010
Create Date: 2026-06-26 15:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260524_0011"
down_revision: str | None = "20260524_0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create legal document and intro video tables."""
    op.create_table(
        "legal_documents",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("object_key", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_legal_documents")),
    )

    op.create_table(
        "intro_video",
        sa.Column("id", sa.String(length=16), nullable=False),
        sa.Column("object_key", sa.Text(), nullable=True),
        sa.Column("telegram_file_id", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_intro_video")),
    )


def downgrade() -> None:
    """Drop legal document and intro video tables."""
    op.drop_table("intro_video")
    op.drop_table("legal_documents")
