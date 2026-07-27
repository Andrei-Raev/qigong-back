"""Business services for content blocks (read API over Directus)."""

from qigong_back.domain.features.content_blocks.entities import (
    ContentBlock,
    ContentBlockImageUrl,
)
from qigong_back.domain.features.content_blocks.exceptions import (
    ContentBlockImageNotFoundError,
    ContentBlockNotFoundError,
)
from qigong_back.domain.features.content_blocks.repositories import ContentBlockRepository
from qigong_back.domain.features.content_blocks.storage import ContentBlockImageUrlSigner


class ContentBlockService:
    """Content block read use cases."""

    def __init__(
        self,
        repo: ContentBlockRepository,
        image_signer: ContentBlockImageUrlSigner,
        image_url_expires_seconds: int,
    ) -> None:
        """Initialize service with repository and URL signer."""
        self._repo = repo
        self._image_signer = image_signer
        self._image_url_expires_seconds = image_url_expires_seconds

    async def list_blocks(self) -> list[ContentBlock]:
        """Return all content blocks."""
        return await self._repo.list_blocks()

    async def get_block(self, block_id: str) -> ContentBlock:
        """Return a content block by id or raise if it does not exist."""
        block = await self._repo.get_by_id(block_id)
        if block is None:
            raise ContentBlockNotFoundError
        return block

    async def get_content_block_image_url(self, block_id: str) -> ContentBlockImageUrl:
        """Return a temporary URL for a content block image."""
        block = await self._repo.get_by_id(block_id)
        if block is None:
            raise ContentBlockNotFoundError
        object_key = await self._repo.get_image_object_key(block_id)
        if object_key is None:
            raise ContentBlockImageNotFoundError
        url = self._image_signer.create_presigned_get_url(
            object_key,
            self._image_url_expires_seconds,
        )
        return ContentBlockImageUrl(url=url, expires_in=self._image_url_expires_seconds)
