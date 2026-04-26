"""Healthcheck response schemas."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Healthcheck response."""

    status: str
