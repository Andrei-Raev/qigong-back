"""Business services for articles (read API over Directus)."""

from uuid import UUID

from qigong_back.domain.features.articles.entities import Article, ArticleImageUrl
from qigong_back.domain.features.articles.exceptions import (
    ArticleImageNotFoundError,
    ArticleNotFoundError,
)
from qigong_back.domain.features.articles.repositories import ArticleRepository
from qigong_back.domain.features.articles.storage import ArticleImageUrlSigner


class ArticleService:
    """Article read use cases."""

    def __init__(
        self,
        repo: ArticleRepository,
        image_signer: ArticleImageUrlSigner,
        image_url_expires_seconds: int,
    ) -> None:
        """Initialize service with repositories and URL signer."""
        self._repo = repo
        self._image_signer = image_signer
        self._image_url_expires_seconds = image_url_expires_seconds

    async def list_articles(self) -> list[Article]:
        """Return articles sorted by display order."""
        return await self._repo.list_articles()

    async def get_article(self, article_id: UUID) -> Article:
        """Return an article by id or raise if it does not exist."""
        article = await self._repo.get_article_by_id(article_id)
        if article is None:
            raise ArticleNotFoundError
        return article

    async def get_article_image_url(self, article_id: UUID) -> ArticleImageUrl:
        """Return a temporary URL for an article image."""
        article = await self._repo.get_article_by_id(article_id)
        if article is None:
            raise ArticleNotFoundError
        if article.image_object_key is None:
            raise ArticleImageNotFoundError

        url = self._image_signer.create_presigned_get_url(
            article.image_object_key,
            self._image_url_expires_seconds,
        )
        return ArticleImageUrl(url=url, expires_in=self._image_url_expires_seconds)
