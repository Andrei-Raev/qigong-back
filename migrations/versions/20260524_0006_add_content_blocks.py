"""Add content_blocks and content_block_media tables.

Revision ID: 20260524_0006
Revises: 20260511_0005
Create Date: 2026-05-24 12:00:00
"""

# ruff: noqa: RUF001

import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260524_0006"
down_revision: str | None = "20260511_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_HOME_MAIN_PAYLOAD = {
    "hero_text": (
        "Цигун в любое время.\nВаш путь к физическому\nи ментальному здоровью\nначинается здесь."
    ),
    "hero_image": {
        "resource_type": "content_block_image",
        "resource_id": "home_main",
    },
    "section_title": "Уроки цигуна для всех уровней",
    "features": [
        "Начните с бесплатных упражнений",
        "Изучайте отдельные курсы",
        "Получите доступ ко всем сессиям по подписке",
        "Занимайтесь в своём темпе, когда удобно",
    ],
}


def upgrade() -> None:
    """Create content block tables and seed home_main."""
    op.create_table(
        "content_blocks",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_blocks")),
    )

    op.create_table(
        "content_block_media",
        sa.Column("block_id", sa.String(length=64), nullable=False),
        sa.Column("object_key", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["block_id"],
            ["content_blocks.id"],
            name=op.f("fk_content_block_media_block_id_content_blocks"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("block_id", name=op.f("pk_content_block_media")),
    )

    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            INSERT INTO content_blocks (id, payload, created_at, updated_at)
            VALUES (:id, CAST(:payload AS JSONB), NOW(), NOW())
            """,
        ),
        {"id": "home_main", "payload": json.dumps(_HOME_MAIN_PAYLOAD)},
    )


def downgrade() -> None:
    """Drop content block tables."""
    op.drop_table("content_block_media")
    op.drop_table("content_blocks")
