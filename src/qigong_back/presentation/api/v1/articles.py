"""Article endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.application.dependencies import get_article_service
from qigong_back.domain.features.articles.exceptions import (
    ArticleImageNotFoundError,
    ArticleNotFoundError,
)
from qigong_back.domain.features.articles.services import ArticleService
from qigong_back.presentation.api.schemas.articles import (
    ArticleImageUrlResponse,
    ArticleResponse,
)

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get("", response_model=list[ArticleResponse])
async def list_articles(
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> list[ArticleResponse]:
    """Return available articles."""
    articles = await service.list_articles()
    return [ArticleResponse.model_validate(article) for article in articles]


@router.get("/{article_id}", response_model=ArticleResponse)
async def get_article(
    article_id: UUID,
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> ArticleResponse:
    """Return a single article by id."""
    try:
        article = await service.get_article(article_id)
    except ArticleNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found",
        ) from error
    return ArticleResponse.model_validate(article)


@router.get("/{article_id}/image", response_model=ArticleImageUrlResponse)
async def get_article_image_url(
    article_id: UUID,
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> ArticleImageUrlResponse:
    """Return a temporary URL for the article image."""
    try:
        image_url = await service.get_article_image_url(article_id)
    except ArticleNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found",
        ) from error
    except ArticleImageNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article image not found",
        ) from error
    return ArticleImageUrlResponse.model_validate(image_url)
