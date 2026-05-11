"""Add courses and exercises, migrate data from lessons.

Revision ID: 20260511_0002
Revises: 20260427_0001
Create Date: 2026-05-11 13:00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260511_0002"
down_revision: str | None = "20260427_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema and migrate data from lessons."""
    op.create_table(
        "courses",
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("for_whom", sa.Text(), nullable=False),
        sa.Column("how_to_practice", sa.Text(), nullable=False),
        sa.Column("is_free", sa.Boolean(), nullable=False),
        sa.Column("preview_image_key", sa.String(length=1024), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_courses")),
    )
    op.create_index(op.f("ix_courses_order_index"), "courses", ["order_index"], unique=False)

    op.create_table(
        "exercises",
        sa.Column("course_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("repetitions", sa.String(length=255), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("video_object_key", sa.String(length=1024), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_exercises_course_id_courses"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exercises")),
    )
    op.create_index(op.f("ix_exercises_course_id"), "exercises", ["course_id"], unique=False)
    op.create_index(op.f("ix_exercises_order_index"), "exercises", ["order_index"], unique=False)

    bind = op.get_bind()
    lesson_count = bind.execute(sa.text("SELECT COUNT(*) FROM lessons")).scalar() or 0
    if lesson_count > 0:
        course_id = str(uuid.uuid4())
        bind.execute(
            sa.text(
                """
                INSERT INTO courses (
                    id, title, description, for_whom, how_to_practice,
                    is_free, preview_image_key, order_index, created_at, updated_at
                ) VALUES (
                    :id, :title, :description, :for_whom, :how_to_practice,
                    :is_free, NULL, 0, NOW(), NOW()
                )
                """,
            ),
            {
                "id": course_id,
                "title": "Практика для шеи и плечей",
                "description": (
                    "Базовый курс цигуна для расслабления и здоровья шеи и плечевого пояса."
                ),
                "for_whom": "Для тех, кто проводит много времени за компьютером.",
                "how_to_practice": (
                    "Выполняйте упражнения последовательно, без рывков, в спокойном темпе."
                ),
                "is_free": True,
            },
        )
        bind.execute(
            sa.text(
                """
                INSERT INTO exercises (
                    id, course_id, title, description, repetitions,
                    order_index, video_object_key, created_at, updated_at
                )
                SELECT
                    id, :course_id, title, COALESCE(description, ''), '',
                    order_index, video_object_key, created_at, updated_at
                FROM lessons
                """,
            ),
            {"course_id": course_id},
        )

    op.drop_index(op.f("ix_lessons_order_index"), table_name="lessons")
    op.drop_table("lessons")


def downgrade() -> None:
    """Restore lessons table and copy data back from exercises."""
    op.create_table(
        "lessons",
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("video_object_key", sa.String(length=1024), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lessons")),
    )
    op.create_index(op.f("ix_lessons_order_index"), "lessons", ["order_index"], unique=False)

    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            INSERT INTO lessons (
                id, title, description, order_index, video_object_key, created_at, updated_at
            )
            SELECT
                id, title, NULLIF(description, ''), order_index, video_object_key,
                created_at, updated_at
            FROM exercises
            """,
        ),
    )

    op.drop_index(op.f("ix_exercises_order_index"), table_name="exercises")
    op.drop_index(op.f("ix_exercises_course_id"), table_name="exercises")
    op.drop_table("exercises")
    op.drop_index(op.f("ix_courses_order_index"), table_name="courses")
    op.drop_table("courses")
