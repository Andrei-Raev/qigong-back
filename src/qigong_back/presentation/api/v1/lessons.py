"""Lesson endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from qigong_back.application.dependencies import get_lesson_service
from qigong_back.domain.features.lessons.services import LessonService
from qigong_back.presentation.api.schemas.lessons import LessonResponse

router = APIRouter(prefix="/lessons", tags=["lessons"])


@router.get("", response_model=list[LessonResponse])
async def list_lessons(
    service: Annotated[LessonService, Depends(get_lesson_service)],
) -> list[LessonResponse]:
    """Return available lessons."""
    lessons = await service.list_lessons()
    return [LessonResponse.model_validate(lesson) for lesson in lessons]
