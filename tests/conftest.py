"""Shared pytest fixtures."""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from qigong_back.application.app import create_app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """Return an HTTP client bound to the ASGI application."""
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
