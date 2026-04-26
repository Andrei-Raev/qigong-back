"""Healthcheck endpoints."""

from fastapi import APIRouter

from qigong_back.presentation.api.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def healthcheck() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(status="ok")


@router.get("/api/v1/health", response_model=HealthResponse)
async def versioned_healthcheck() -> HealthResponse:
    """Return versioned service health status."""
    return HealthResponse(status="ok")
