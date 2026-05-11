"""SQLAlchemy article repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.articles.entities import Article, ArticleType
from qigong_back.domain.features.articles.repositories import ArticleRepository
from qigong_back.infra.db.models.article import ArticleModel


class SqlAlchemyArticleRepository(ArticleRepository):
    """SQLAlchemy implementation of the article repository contract."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with an async SQLAlchemy session."""
        self._session = session

    async def list_articles(self) -> list[Article]:
        """Return all articles ordered by display index."""
        result = await self._session.scalars(
            select(ArticleModel).order_by(ArticleModel.order_index.asc()),
        )
        return [self._to_domain(model) for model in result.all()]

    async def get_article_by_id(self, article_id: UUID) -> Article | None:
        """Return an article by id if it exists."""
        model = await self._session.get(ArticleModel, article_id)
        if model is None:
            return None
        return self._to_domain(model)

    @staticmethod
    def _to_domain(model: ArticleModel) -> Article:
        """Map SQLAlchemy article model to domain entity."""
        return Article(
            id=model.id,
            title=model.title,
            content=model.content,
            article_type=ArticleType(model.article_type),
            order_index=model.order_index,
            image_object_key=model.image_object_key,
        )
