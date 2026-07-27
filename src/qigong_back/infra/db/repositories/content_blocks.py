"""SQLAlchemy content block repository (read-only over Directus)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.content_blocks.entities import ContentBlock
from qigong_back.domain.features.content_blocks.repositories import ContentBlockRepository
from qigong_back.infra.db.models.content_block import ContentBlockModel
from qigong_back.infra.db.repositories.cms_files import DirectusFileKeyResolver


class SqlAlchemyContentBlockRepository(ContentBlockRepository):
    """SQLAlchemy implementation of the content block repository contract."""

    def __init__(self, session: AsyncSession, file_resolver: DirectusFileKeyResolver) -> None:
        """Initialize repository with a session and a file-key resolver."""
        self._session = session
        self._files = file_resolver

    async def list_blocks(self) -> list[ContentBlock]:
        """Return all content blocks ordered by id."""
        result = await self._session.scalars(
            select(ContentBlockModel).order_by(ContentBlockModel.id.asc()),
        )
        return [self._to_domain(model) for model in result.all()]

    async def get_by_id(self, block_id: str) -> ContentBlock | None:
        """Return a content block by id if it exists."""
        model = await self._session.get(ContentBlockModel, block_id)
        if model is None:
            return None
        return self._to_domain(model)

    async def get_image_object_key(self, block_id: str) -> str | None:
        """Return the object key for a block image, resolving its file ref."""
        model = await self._session.get(ContentBlockModel, block_id)
        if model is None:
            return None
        return await self._files.resolve(model.image)

    @staticmethod
    def _to_domain(model: ContentBlockModel) -> ContentBlock:
        """Map SQLAlchemy content block model to domain entity."""
        return ContentBlock(id=model.id, payload=dict(model.payload))
