"""Content block endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.application.dependencies import get_content_block_service
from qigong_back.domain.features.content_blocks.exceptions import ContentBlockNotFoundError
from qigong_back.domain.features.content_blocks.services import ContentBlockService
from qigong_back.presentation.api.schemas.content_blocks import ContentBlockResponse

router = APIRouter(prefix="/content-blocks", tags=["content-blocks"])


@router.get("/{block_id}", response_model=ContentBlockResponse)
async def get_content_block(
    block_id: str,
    service: Annotated[ContentBlockService, Depends(get_content_block_service)],
) -> ContentBlockResponse:
    """Return a CMS content block by stable id."""
    try:
        block = await service.get_block(block_id)
    except ContentBlockNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content block not found",
        ) from error
    return ContentBlockResponse.model_validate(block)
