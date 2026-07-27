"""Content block endpoint tests."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import get_content_block_service
from qigong_back.domain.features.content_blocks.entities import ContentBlock
from qigong_back.domain.features.content_blocks.services import ContentBlockService

ADMIN_KEY = "secret-admin-for-tests"
HOME_MAIN = ContentBlock(
    id="home_main",
    payload={
        "hero_text": "Hello",
        "features": ["A", "B"],
    },
)


class FakeContentBlockRepository:
    """In-memory content block repository for API tests."""

    def __init__(self, blocks: dict[str, ContentBlock], media: dict[str, str]) -> None:
        self._blocks = blocks
        self._media = media

    async def list_blocks(self) -> list[ContentBlock]:
        return sorted(self._blocks.values(), key=lambda block: block.id)

    async def get_by_id(self, block_id: str) -> ContentBlock | None:
        return self._blocks.get(block_id)

    async def get_image_object_key(self, block_id: str) -> str | None:
        return self._media.get(block_id)


class FakeUrlSigner:
    """Fake URL signer for content block image tests."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        return f"https://storage.local/{object_key}?expires={expires_in}"


def _service(
    blocks: dict[str, ContentBlock],
    media: dict[str, str] | None = None,
) -> ContentBlockService:
    return ContentBlockService(
        repo=FakeContentBlockRepository(blocks, media or {}),
        image_signer=FakeUrlSigner(),
        image_url_expires_seconds=900,
    )


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """App with admin API key from the environment."""
    monkeypatch.setenv("ADMIN_API_KEY", ADMIN_KEY)
    from qigong_back.infra.config import get_settings

    get_settings.cache_clear()
    from qigong_back.application.app import create_app

    application = create_app()
    yield application
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _clear_dependency_overrides(app: FastAPI) -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


async def test_get_home_main_returns_payload(app: FastAPI, client: AsyncClient) -> None:
    """Public endpoint returns seeded-like home_main payload."""
    app.dependency_overrides[get_content_block_service] = lambda: _service(
        {"home_main": HOME_MAIN},
    )

    response = await client.get("/api/v1/content-blocks/home_main")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == "home_main"
    assert body["payload"]["features"] == ["A", "B"]
    assert "image_object_key" not in body


async def test_get_unknown_block_returns_404(app: FastAPI, client: AsyncClient) -> None:
    """Unknown block id returns 404."""
    app.dependency_overrides[get_content_block_service] = lambda: _service({})

    response = await client.get("/api/v1/content-blocks/unknown")

    assert response.status_code == 404


async def test_get_subscription_teacher_block(app: FastAPI, client: AsyncClient) -> None:
    """Public endpoint returns subscription_teacher content block."""
    block = ContentBlock(
        id="subscription_teacher",
        payload={
            "section_title": "О преподавателе",  # noqa: RUF001
            "name": "Диана",
            "paragraphs": ["Bio paragraph one", "Bio paragraph two"],
            "portrait_image": {
                "resource_type": "content_block_image",
                "resource_id": "subscription_teacher",
            },
        },
    )
    app.dependency_overrides[get_content_block_service] = lambda: _service(
        {"subscription_teacher": block},
    )

    response = await client.get("/api/v1/content-blocks/subscription_teacher")

    assert response.status_code == 200
    body = response.json()
    assert body["payload"]["name"] == "Диана"
    assert len(body["payload"]["paragraphs"]) == 2
