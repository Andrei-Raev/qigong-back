"""Lesson endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.application.dependencies import get_lesson_service
from qigong_back.domain.features.lessons.exceptions import (
    LessonNotFoundError,
    LessonVideoNotFoundError,
)
from qigong_back.domain.features.lessons.services import LessonService
from qigong_back.presentation.api.schemas.lessons import LessonResponse, LessonVideoUrlResponse

router = APIRouter(prefix="/lessons", tags=["lessons"])


@router.get("", response_model=list[LessonResponse])
async def list_lessons(
    service: Annotated[LessonService, Depends(get_lesson_service)],
) -> list[LessonResponse]:
    """Return available lessons."""
    lessons = await service.list_lessons()
    return [LessonResponse.model_validate(lesson) for lesson in lessons]


@router.get("/{lesson_id}/video", response_model=LessonVideoUrlResponse)
async def get_lesson_video_url(
    lesson_id: UUID,
    service: Annotated[LessonService, Depends(get_lesson_service)],
) -> LessonVideoUrlResponse:
    """Return a temporary URL for lesson video playback."""
    try:
        video_url = await service.get_lesson_video_url(lesson_id)
    except LessonNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found.",
        ) from error
    except LessonVideoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson video not found.",
        ) from error

    return LessonVideoUrlResponse.model_validate(video_url)
