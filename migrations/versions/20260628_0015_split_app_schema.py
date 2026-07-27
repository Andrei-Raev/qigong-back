"""Move runtime tables and their enums from public to the app schema.

Part of the Directus CMS migration: content now lives in schema ``cms`` (owned by
Directus), so the backend's own runtime tables move to schema ``app`` (owned by
Alembic). This relocates the three runtime tables and their PostgreSQL enum types
with ``ALTER ... SET SCHEMA`` (data, constraints and indexes are preserved).

Legacy content tables are intentionally LEFT in ``public`` here; they are dropped
in a later, separately-gated migration once the cms-backed reads are verified.
The ``alembic_version`` table stays in ``public`` (Alembic's default).

Revision ID: 20260628_0015
Revises: 20260524_0014
Create Date: 2026-06-28 00:00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20260628_0015"
down_revision: str | None = "20260524_0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RUNTIME_TABLES = ("users", "subscriptions", "bot_notifications")
# Only the RUNTIME enums move to app. ``article_type_enum`` is deliberately left
# in public: it belongs to the legacy ``articles`` content table (Directus owns
# the cms copy as a varchar) and is dropped with the legacy tables in 0016. Do
# NOT add it here — moving it would orphan the still-public articles.article_type.
RUNTIME_ENUMS = ("plan_type_enum", "notification_type_enum", "notification_status_enum")


def upgrade() -> None:
    """Relocate runtime tables and enums into the ``app`` schema."""
    op.execute("CREATE SCHEMA IF NOT EXISTS app")
    # Move the enum types first so the relocated columns keep a clean reference.
    for enum_name in RUNTIME_ENUMS:
        op.execute(f"ALTER TYPE public.{enum_name} SET SCHEMA app")
    for table in RUNTIME_TABLES:
        op.execute(f"ALTER TABLE public.{table} SET SCHEMA app")


def downgrade() -> None:
    """Move the runtime tables and enums back to ``public``."""
    for table in RUNTIME_TABLES:
        op.execute(f"ALTER TABLE app.{table} SET SCHEMA public")
    for enum_name in RUNTIME_ENUMS:
        op.execute(f"ALTER TYPE app.{enum_name} SET SCHEMA public")
    # Drops only if empty (it is — tables and enums just moved back).
    op.execute("DROP SCHEMA IF EXISTS app")
