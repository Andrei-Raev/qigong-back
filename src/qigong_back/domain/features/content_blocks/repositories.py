"""Repository contracts for the content blocks feature (read-only over Directus)."""

from typing import Protocol

from qigong_back.domain.features.content_blocks.entities import ContentBlock


class ContentBlockRepository(Protocol):
    """Read contract for content blocks."""

    async def list_blocks(self) -> list[ContentBlock]:
        """Return all content blocks."""

    async def get_by_id(self, block_id: str) -> ContentBlock | None:
        """Return a content block by id if it exists."""

    async def get_image_object_key(self, block_id: str) -> str | None:
        """Return the object key for a block image, if set."""
