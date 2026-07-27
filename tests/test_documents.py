"""Public legal documents endpoint tests."""

from collections.abc import Iterator

import pytest
from fakes_documents import document_service
from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import get_legal_document_service
from qigong_back.infra.config import get_settings

ADMIN_KEY = "secret-admin-for-tests"


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """App with admin API key from the environment."""
    monkeypatch.setenv("ADMIN_API_KEY", ADMIN_KEY)
    get_settings.cache_clear()
    from qigong_back.application.app import create_app

    application = create_app()
    yield application
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _clear_dependency_overrides(app: FastAPI) -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


async def test_list_documents_returns_uploaded_only(app: FastAPI, client: AsyncClient) -> None:
    """Public endpoint returns key/title/url for each uploaded document."""
    app.dependency_overrides[get_legal_document_service] = lambda: document_service(
        {
            "offer": "documents/offer/abc.pdf",
            "privacy": "documents/privacy/def.pdf",
            "consent": "documents/consent/ghi.pdf",
        },
    )

    response = await client.get("/api/v1/documents")

    assert response.status_code == 200
    body = response.json()
    assert {item["key"] for item in body} == {"offer", "privacy", "consent"}
    by_key = {item["key"]: item for item in body}
    assert by_key["offer"]["title"] == "Публичная оферта"
    assert by_key["privacy"]["title"] == "Политика конфиденциальности"
    assert by_key["consent"]["title"] == "Согласие на обработку персональных данных"
    assert by_key["offer"]["url"].startswith("https://storage.local/documents/offer/")


async def test_list_documents_empty_when_none_uploaded(app: FastAPI, client: AsyncClient) -> None:
    """No uploaded documents yields an empty list (no placeholder URLs)."""
    app.dependency_overrides[get_legal_document_service] = lambda: document_service({})

    response = await client.get("/api/v1/documents")

    assert response.status_code == 200
    assert response.json() == []
