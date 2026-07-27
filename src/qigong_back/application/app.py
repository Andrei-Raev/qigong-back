"""FastAPI application factory."""

from fastapi import FastAPI

from qigong_back.application.lifespan import lifespan
from qigong_back.infra.config import get_settings
from qigong_back.infra.logging import configure_logging
from qigong_back.presentation.api.router import router as api_router


def create_app() -> FastAPI:
    """Create and configure a FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.logging)

    app = FastAPI(
        title=settings.app.name,
        version=settings.app.version,
        description=(
            "Backend for Dai Qi qigong app. Admin endpoints under /api/v1/admin require "
            "the X-Admin-Key header."
        ),
        debug=settings.app.debug,
        lifespan=lifespan,
    )
    app.include_router(api_router)
    return app
