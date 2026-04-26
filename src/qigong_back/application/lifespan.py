"""Application lifecycle management."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from qigong_back.infra.db.session import dispose_engine

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage application resources."""
    logger.info("Application startup")
    try:
        yield
    finally:
        await dispose_engine()
        logger.info("Application shutdown")
