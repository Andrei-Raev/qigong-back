"""Article API schemas."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ArticleResponse(BaseModel):
    """Article response returned by the public API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    content: str
    article_type: str
    order_index: int
    has_image: bool


class ArticleImageUrlResponse(BaseModel):
    """Temporary URL for article image."""

    model_config = ConfigDict(from_attributes=True)

    url: str
    expires_in: int
