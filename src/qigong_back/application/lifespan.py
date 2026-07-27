"""Application lifecycle management."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI

from qigong_back.application.scheduler import build_scheduler
from qigong_back.infra.config import get_settings
from qigong_back.infra.db.session import dispose_engine

logger = structlog.get_logger()


def _scheduler_enabled() -> bool:
    """Return whether the background scheduler should run.

    It is suppressed under pytest so the unit suite stays fast and
    deterministic, and can also be disabled explicitly via settings.
    """
    if "PYTEST_CURRENT_TEST" in os.environ:
        return False
    return get_settings().scheduler.enabled


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage application resources."""
    logger.info("Application startup")
    scheduler: AsyncIOScheduler | None = None
    if _scheduler_enabled():
        scheduler = build_scheduler(get_settings().scheduler)
        scheduler.start()
        logger.info("Scheduler started")
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)
            logger.info("Scheduler stopped")
        await dispose_engine()
        logger.info("Application shutdown")
