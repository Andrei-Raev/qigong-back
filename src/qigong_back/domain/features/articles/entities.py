"""Article domain entities."""

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class ArticleType(StrEnum):
    """Supported article types for home screen content."""

    HOW_TO_PRACTICE = "how_to_practice"
    WHAT_YOU_NEED = "what_you_need"
    ABOUT_TRAINER = "about_trainer"


@dataclass(frozen=True, slots=True)
class Article:
    """Public article entity.

    ``image_object_key`` is the resolved object key for the image (``None`` when
    unset), produced by the repository from the Directus file reference.
    """

    id: UUID
    title: str
    content: str
    article_type: ArticleType
    order_index: int
    image_object_key: str | None

    @property
    def has_image(self) -> bool:
        """Return whether the article has an attached image."""
        return self.image_object_key is not None


@dataclass(frozen=True, slots=True)
class ArticleImageUrl:
    """Presigned URL for article image."""

    url: str
    expires_in: int
