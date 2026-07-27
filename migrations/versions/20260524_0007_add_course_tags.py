"""Add course_tags, courses.tag_id, and subscription_teacher content block.

Revision ID: 20260524_0007
Revises: 20260524_0006
Create Date: 2026-05-24 14:00:00
"""

# ruff: noqa: RUF001

import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260524_0007"
down_revision: str | None = "20260524_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SUBSCRIPTION_TEACHER_PAYLOAD = {
    "section_title": "О преподавателе",
    "name": "Диана",
    "paragraphs": [
        "Краткая биография преподавателя — первый абзац.",
        "Второй абзац о методике и миссии Dai Qi.",
    ],
    "portrait_image": {
        "resource_type": "content_block_image",
        "resource_id": "subscription_teacher",
    },
}


def upgrade() -> None:
    """Create course tags, assign courses to tags, seed subscription_teacher block."""
    op.create_table(
        "course_tags",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_course_tags")),
    )
    op.create_index(
        op.f("ix_course_tags_order_index"),
        "course_tags",
        ["order_index"],
        unique=False,
    )

    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            INSERT INTO course_tags (id, label, order_index, created_at, updated_at)
            VALUES
                ('beginner', 'Начинающим', 1, NOW(), NOW()),
                ('free', 'Бесплатно', 2, NOW(), NOW()),
                ('advanced', 'Продвинутым', 3, NOW(), NOW()),
                ('other', 'Прочее', 99, NOW(), NOW())
            """,
        ),
    )

    op.add_column(
        "courses",
        sa.Column("tag_id", sa.String(length=64), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_courses_tag_id_course_tags"),
        "courses",
        "course_tags",
        ["tag_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(op.f("ix_courses_tag_id"), "courses", ["tag_id"], unique=False)

    bind.execute(
        sa.text(
            """
            UPDATE courses
            SET tag_id = CASE WHEN is_free THEN 'free' ELSE 'beginner' END
            WHERE tag_id IS NULL
            """,
        ),
    )

    op.alter_column("courses", "tag_id", nullable=False)

    bind.execute(
        sa.text(
            """
            INSERT INTO content_blocks (id, payload, created_at, updated_at)
            VALUES (
                'subscription_teacher',
                CAST(:payload AS JSONB),
                NOW(),
                NOW()
            )
            ON CONFLICT (id) DO NOTHING
            """,
        ),
        {"payload": json.dumps(_SUBSCRIPTION_TEACHER_PAYLOAD)},
    )


def downgrade() -> None:
    """Remove course tags and tag_id from courses."""
    bind = op.get_bind()
    bind.execute(
        sa.text("DELETE FROM content_blocks WHERE id = 'subscription_teacher'"),
    )

    op.drop_index(op.f("ix_courses_tag_id"), table_name="courses")
    op.drop_constraint(op.f("fk_courses_tag_id_course_tags"), "courses", type_="foreignkey")
    op.drop_column("courses", "tag_id")
    op.drop_index(op.f("ix_course_tags_order_index"), table_name="course_tags")
    op.drop_table("course_tags")
