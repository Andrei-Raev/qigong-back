"""Background scheduler for daily notification sweeps."""

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from qigong_back.domain.features.notifications.services import NotificationService
from qigong_back.infra.config import SchedulerSettings
from qigong_back.infra.db.repositories.notifications import (
    SqlAlchemyNotificationRepository,
    SqlAlchemySubscriberRepository,
)
from qigong_back.infra.db.session import AsyncSessionLocal

logger = structlog.get_logger()


async def run_expiry_sweep() -> None:
    """Enqueue ``expiry_3d`` notifications for subscriptions expiring soon.

    Opens its own session so it is independent of any request lifecycle, and
    commits the queued notifications on success.
    """
    async with AsyncSessionLocal() as session:
        service = NotificationService(
            repo=SqlAlchemyNotificationRepository(session),
            subscriber_repo=SqlAlchemySubscriberRepository(session),
        )
        try:
            queued = await service.enqueue_expiry_warnings()
            await session.commit()
        except Exception:
            await session.rollback()
            logger.exception("expiry_sweep_failed")
            raise
        logger.info("expiry_sweep_completed", queued=queued)


def build_scheduler(settings: SchedulerSettings) -> AsyncIOScheduler:
    """Create a scheduler with the daily expiry sweep job registered."""
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        run_expiry_sweep,
        trigger="cron",
        hour=settings.expiry_sweep_hour,
        minute=0,
        id="expiry_3d_sweep",
        replace_existing=True,
    )
    return scheduler
