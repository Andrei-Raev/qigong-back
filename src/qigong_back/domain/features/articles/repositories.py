"""Repository contracts for the article feature."""

from typing import Protocol
from uuid import UUID

from qigong_back.domain.features.articles.entities import Article


class ArticleRepository(Protocol):
    """Storage contract for articles."""

    async def list_articles(self) -> list[Article]:
        """Return all available articles ordered for display."""

    async def get_article_by_id(self, article_id: UUID) -> Article | None:
        """Return an article by id if it exists."""
