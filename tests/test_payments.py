"""Payment endpoint tests."""

from uuid import UUID

from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.presentation.api.dependencies.auth import get_current_user_id

USER_ID = UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")


async def test_create_payment_is_temporarily_unavailable(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Payment creation should report that payments are temporarily unavailable."""
    app.dependency_overrides[get_current_user_id] = lambda: USER_ID

    response = await client.post("/api/v1/payments/create", json={"plan_type": "bot_monthly"})

    assert response.status_code == 503
    assert response.json() == {"detail": "Оплата временно недоступна."}


async def test_create_payment_requires_auth(client: AsyncClient) -> None:
    """Payment creation should require an authenticated user."""
    response = await client.post("/api/v1/payments/create", json={})

    assert response.status_code == 401
