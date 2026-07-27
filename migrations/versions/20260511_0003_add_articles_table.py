"""Add articles table.

Revision ID: 20260511_0003
Revises: 20260511_0002
Create Date: 2026-05-11 13:40:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260511_0003"
down_revision: str | None = "20260511_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema by adding articles table."""
    # create_type=False prevents op.create_table() from re-emitting CREATE TYPE
    # for this enum (which would raise DuplicateObject on the second pass).
    # We create the type explicitly with checkfirst=True instead.
    article_type_enum = postgresql.ENUM(
        "how_to_practice",
        "what_you_need",
        "about_trainer",
        name="article_type_enum",
        create_type=False,
    )
    article_type_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "articles",
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("article_type", article_type_enum, nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("image_object_key", sa.String(length=1024), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_articles")),
    )
    op.create_index(op.f("ix_articles_order_index"), "articles", ["order_index"], unique=False)
    op.create_index(op.f("ix_articles_article_type"), "articles", ["article_type"], unique=False)


def downgrade() -> None:
    """Downgrade database schema by dropping articles table."""
    op.drop_index(op.f("ix_articles_article_type"), table_name="articles")
    op.drop_index(op.f("ix_articles_order_index"), table_name="articles")
    op.drop_table("articles")
    postgresql.ENUM(name="article_type_enum").drop(op.get_bind(), checkfirst=True)
