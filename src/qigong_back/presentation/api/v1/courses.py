"""Course endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.application.dependencies import get_course_service
from qigong_back.domain.features.courses.exceptions import (
    CourseNotFoundError,
    CoursePreviewNotFoundError,
    ExerciseNotFoundError,
    ExerciseVideoNotFoundError,
)
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.presentation.api.schemas.courses import (
    CourseResponse,
    ExerciseResponse,
    PreviewUrlResponse,
    VideoUrlResponse,
)

router = APIRouter(prefix="/courses", tags=["courses"])


@router.get("", response_model=list[CourseResponse])
async def list_courses(
    service: Annotated[CourseService, Depends(get_course_service)],
) -> list[CourseResponse]:
    """Return available courses."""
    courses = await service.list_courses()
    return [CourseResponse.model_validate(course) for course in courses]


@router.get("/{course_id}", response_model=CourseResponse)
async def get_course(
    course_id: UUID,
    service: Annotated[CourseService, Depends(get_course_service)],
) -> CourseResponse:
    """Return a single course by id."""
    try:
        course = await service.get_course(course_id)
    except CourseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found.",
        ) from error
    return CourseResponse.model_validate(course)


@router.get("/{course_id}/preview", response_model=PreviewUrlResponse)
async def get_course_preview_url(
    course_id: UUID,
    service: Annotated[CourseService, Depends(get_course_service)],
) -> PreviewUrlResponse:
    """Return a temporary URL for the course preview image."""
    try:
        preview = await service.get_course_preview_url(course_id)
    except CourseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found.",
        ) from error
    except CoursePreviewNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course preview not found.",
        ) from error
    return PreviewUrlResponse.model_validate(preview)


@router.get("/{course_id}/exercises", response_model=list[ExerciseResponse])
async def list_course_exercises(
    course_id: UUID,
    service: Annotated[CourseService, Depends(get_course_service)],
) -> list[ExerciseResponse]:
    """Return exercises of a course."""
    try:
        exercises = await service.list_exercises(course_id)
    except CourseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found.",
        ) from error
    return [ExerciseResponse.model_validate(exercise) for exercise in exercises]


@router.get(
    "/{course_id}/exercises/{exercise_id}/video",
    response_model=VideoUrlResponse,
)
async def get_exercise_video_url(
    course_id: UUID,
    exercise_id: UUID,
    service: Annotated[CourseService, Depends(get_course_service)],
) -> VideoUrlResponse:
    """Return a temporary URL for exercise video playback."""
    try:
        video_url = await service.get_exercise_video_url(course_id, exercise_id)
    except CourseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found.",
        ) from error
    except ExerciseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exercise not found.",
        ) from error
    except ExerciseVideoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exercise video not found.",
        ) from error

    return VideoUrlResponse.model_validate(video_url)
