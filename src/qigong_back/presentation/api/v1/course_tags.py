"""Course tag endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from qigong_back.application.dependencies import get_course_tag_service
from qigong_back.domain.features.course_tags.services import CourseTagService
from qigong_back.presentation.api.schemas.course_tags import CourseTagResponse

router = APIRouter(prefix="/course-tags", tags=["course-tags"])


@router.get("", response_model=list[CourseTagResponse])
async def list_course_tags(
    service: Annotated[CourseTagService, Depends(get_course_tag_service)],
) -> list[CourseTagResponse]:
    """Return all course tags for catalog grouping."""
    tags = await service.list_tags()
    return [CourseTagResponse.model_validate(tag) for tag in tags]
