"""Article endpoint tests."""

from uuid import UUID, uuid4

from fakes_media import media_url_service
from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import get_article_service, get_media_url_service
from qigong_back.domain.features.articles.entities import Article, ArticleType
from qigong_back.domain.features.articles.services import ArticleService

ARTICLE_ID = UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")


def _make_article(
    *,
    article_id: UUID = ARTICLE_ID,
    order_index: int = 0,
    article_type: ArticleType = ArticleType.HOW_TO_PRACTICE,
    image_object_key: str | None = None,
) -> Article:
    """Build an article entity for tests."""
    return Article(
        id=article_id,
        title="How to practice",
        content="Breathe slowly and keep posture stable.",
        article_type=article_type,
        order_index=order_index,
        image_object_key=image_object_key,
    )


class FakeArticleRepository:
    """In-memory article repository for API tests."""

    def __init__(self, articles: list[Article]) -> None:
        """Initialize repository with a list of articles."""
        self._articles = articles

    async def list_articles(self) -> list[Article]:
        """Return configured articles ordered by display index."""
        return sorted(self._articles, key=lambda article: article.order_index)

    async def get_article_by_id(self, article_id: UUID) -> Article | None:
        """Return the matching article or None."""
        for article in self._articles:
            if article.id == article_id:
                return article
        return None


class FakeUrlSigner:
    """Fake URL signer for API tests."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Return a deterministic fake URL."""
        return f"https://storage.local/{object_key}?expires={expires_in}"


def _override_service(articles: list[Article]) -> ArticleService:
    """Build an article service with fake dependencies."""
    return ArticleService(
        repo=FakeArticleRepository(articles),
        image_signer=FakeUrlSigner(),
        image_url_expires_seconds=900,
    )


async def test_list_articles_returns_empty_list(app: FastAPI, client: AsyncClient) -> None:
    """List endpoint should return empty list when no articles exist."""
    app.dependency_overrides[get_article_service] = lambda: _override_service([])

    response = await client.get("/api/v1/articles")

    assert response.status_code == 200
    assert response.json() == []


async def test_list_articles_returns_ordered_articles(app: FastAPI, client: AsyncClient) -> None:
    """List endpoint should return articles ordered by order_index."""
    first = _make_article(order_index=1, article_type=ArticleType.WHAT_YOU_NEED)
    second = _make_article(
        article_id=uuid4(),
        order_index=0,
        article_type=ArticleType.HOW_TO_PRACTICE,
    )
    app.dependency_overrides[get_article_service] = lambda: _override_service([first, second])

    response = await client.get("/api/v1/articles")

    assert response.status_code == 200
    body = response.json()
    assert [item["order_index"] for item in body] == [0, 1]
    assert body[0]["article_type"] == "how_to_practice"
    assert "image_object_key" not in body[0]


async def test_get_article_returns_article(app: FastAPI, client: AsyncClient) -> None:
    """Detail endpoint should return a single article."""
    article = _make_article(article_type=ArticleType.ABOUT_TRAINER)
    app.dependency_overrides[get_article_service] = lambda: _override_service([article])

    response = await client.get(f"/api/v1/articles/{ARTICLE_ID}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(ARTICLE_ID)
    assert body["article_type"] == "about_trainer"


async def test_get_article_returns_404_when_missing(app: FastAPI, client: AsyncClient) -> None:
    """Detail endpoint should return 404 for an unknown article."""
    app.dependency_overrides[get_article_service] = lambda: _override_service([])

    response = await client.get(f"/api/v1/articles/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Article not found"}


async def test_get_article_image_returns_404_without_image(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Image endpoint should return 404 when no image is attached."""
    article = _make_article(article_type=ArticleType.ABOUT_TRAINER, image_object_key=None)
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(articles=[article])

    response = await client.get(f"/api/v1/articles/{ARTICLE_ID}/image")

    assert response.status_code == 404
    assert response.json() == {"detail": "Article image not found"}


async def test_get_article_image_returns_presigned_url(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Image endpoint should return a presigned URL."""
    article = _make_article(
        article_type=ArticleType.ABOUT_TRAINER,
        image_object_key="images/trainer.jpg",
    )
    app.dependency_overrides[get_media_url_service] = lambda: media_url_service(articles=[article])

    response = await client.get(f"/api/v1/articles/{ARTICLE_ID}/image")

    assert response.status_code == 200
    assert response.json() == {
        "url": "https://storage.local/images/trainer.jpg?expires=900",
        "expires_in": 900,
    }
