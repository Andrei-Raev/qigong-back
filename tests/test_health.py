"""Healthcheck endpoint tests."""

from httpx import AsyncClient


async def test_healthcheck_returns_ok(client: AsyncClient) -> None:
    """Healthcheck should return an OK status."""
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_versioned_healthcheck_returns_ok(client: AsyncClient) -> None:
    """Versioned healthcheck should return an OK status."""
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
