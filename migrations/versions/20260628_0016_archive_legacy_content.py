"""Archive legacy public content tables into the ``legacy`` schema.

Phase 3 of the Directus CMS migration moved all content *reads* to schema ``cms``
(owned by Directus) and the runtime tables to ``app`` (migration 0015). The
original content tables left in ``public`` are now unused by the application.

Rather than drop them, this migration relocates them — with their data, indexes
and foreign keys intact — into a dedicated ``legacy`` schema. That keeps a safety
copy while removing them from ``public``, so neither application code nor Directus
can accidentally treat them as live tables. ``legacy`` is excluded from Alembic's
reflection (``include_name`` only admits ``app``), so autogenerate ignores it.

``alembic_version`` stays in ``public`` (Alembic's version table). The legacy
``article_type_enum`` moves alongside the ``articles`` table that owns it.

To fully delete the archive later, drop the ``legacy`` schema by hand once the
cms-backed app has been confirmed stable in production.

Revision ID: 20260628_0016
Revises: 20260628_0015
Create Date: 2026-06-28 00:00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20260628_0016"
down_revision: str | None = "20260628_0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Legacy content tables superseded by the ``cms`` schema. ``content_block_media``
# is included: it was folded into ``cms.content_blocks.image`` and is now dead.
LEGACY_TABLES = (
    "articles",
    "content_block_media",
    "content_blocks",
    "course_tags",
    "courses",
    "exercises",
    "intro_video",
    "legal_documents",
)
# Content enum that belongs to the legacy ``articles`` table (Directus stores the
# cms copy as a plain varchar). It moves with the archive.
LEGACY_ENUMS = ("article_type_enum",)


def upgrade() -> None:
    """Relocate the legacy content tables and enum into the ``legacy`` schema."""
    op.execute("CREATE SCHEMA IF NOT EXISTS legacy")
    # Move the enum first so the relocated column keeps a clean type reference.
    for enum_name in LEGACY_ENUMS:
        op.execute(f"ALTER TYPE public.{enum_name} SET SCHEMA legacy")
    for table in LEGACY_TABLES:
        op.execute(f"ALTER TABLE public.{table} SET SCHEMA legacy")


def downgrade() -> None:
    """Move the legacy content tables and enum back to ``public``."""
    for table in LEGACY_TABLES:
        op.execute(f"ALTER TABLE legacy.{table} SET SCHEMA public")
    for enum_name in LEGACY_ENUMS:
        op.execute(f"ALTER TYPE legacy.{enum_name} SET SCHEMA public")
    # Drops only if empty (it is — tables and enum just moved back).
    op.execute("DROP SCHEMA IF EXISTS legacy")
