"""Async SQLAlchemy runtime."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from qigong_back.infra.config import get_settings

_database_settings = get_settings().database

engine: AsyncEngine = create_async_engine(
    _database_settings.url,
    echo=_database_settings.echo,
    pool_pre_ping=True,
    pool_size=_database_settings.pool_size,
    max_overflow=_database_settings.max_overflow,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autoflush=False,
    expire_on_commit=False,
)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Yield an async database session, committing on clean exit."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def dispose_engine() -> None:
    """Dispose database connection pool."""
    await engine.dispose()
