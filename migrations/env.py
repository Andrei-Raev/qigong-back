# type: ignore

"""Alembic migration environment."""

from logging.config import fileConfig
from typing import TYPE_CHECKING

from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import URL, make_url

from qigong_back.infra.config import get_settings
from qigong_back.infra.db import models  # noqa: F401  # pyright: ignore[reportUnusedImport]
from qigong_back.infra.db.base import AppBase

if TYPE_CHECKING:
    from alembic.context import (
        Config,
        begin_transaction,
        configure,
        is_offline_mode,
        run_migrations,
    )

    context.config = Config()
    context.configure = configure
    context.begin_transaction = begin_transaction
    context.run_migrations = run_migrations
    context.is_offline_mode = is_offline_mode

config: Config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Alembic manages ONLY the `app` schema (runtime tables). Content lives in `cms`
# and is owned by Directus; ``AppBase.metadata`` deliberately excludes it.
target_metadata = AppBase.metadata


def _include_name(name, type_, parent_names):  # noqa: ANN001, ANN202, ARG001
    """Restrict reflection/autogenerate to the ``app`` schema.

    With ``include_schemas=True`` Alembic would otherwise reflect every schema
    (including ``cms`` and ``directus_*``) and try to drop tables it does not
    manage. Limiting the reflected schemas to ``app`` keeps the migration
    boundary clean.
    """
    if type_ == "schema":
        return name == "app"
    return True


def _to_sync_url(url: str) -> str:
    """Convert async SQLAlchemy URL to a sync URL for Alembic."""
    parsed_url: URL = make_url(url)
    async_to_sync_drivers = {
        "postgresql+asyncpg": "postgresql+psycopg",
    }
    sync_driver = async_to_sync_drivers.get(parsed_url.drivername, parsed_url.drivername)
    return parsed_url.set(drivername=sync_driver).render_as_string(hide_password=False)


def _get_alembic_url() -> str:
    """Return database URL for migrations."""
    return _to_sync_url(get_settings().database.url)


def run_migrations_offline() -> None:
    """Run migrations in offline mode."""
    url = _get_alembic_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        transaction_per_migration=True,
        include_schemas=True,
        include_name=_include_name,
        version_table_schema="public",
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in online mode."""
    url = _get_alembic_url()
    connectable = create_engine(url, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            transaction_per_migration=True,
            include_schemas=True,
            include_name=_include_name,
            version_table_schema="public",
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
