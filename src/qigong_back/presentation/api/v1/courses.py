"""Course endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.application.dependencies import get_course_service, get_media_url_service
from qigong_back.domain.features.courses.exceptions import (
    CourseNotFoundError,
    CoursePreviewNotFoundError,
    ExerciseNotFoundError,
    ExerciseVideoNotFoundError,
)
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.media.entities import MediaResourceType
from qigong_back.domain.features.media.services import MediaUrlService
from qigong_back.presentation.api.dependencies.access import require_course_content_access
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


@router.get(
    "/{course_id}/preview",
    response_model=PreviewUrlResponse,
    deprecated=True,
    description="Deprecated: use GET /api/v1/media/course_preview/{course_id} instead.",
)
async def get_course_preview_url(
    course_id: UUID,
    media_service: Annotated[MediaUrlService, Depends(get_media_url_service)],
) -> PreviewUrlResponse:
    """Return a temporary URL for the course preview image."""
    try:
        media_url = await media_service.get_media_url(
            MediaResourceType.COURSE_PREVIEW,
            str(course_id),
        )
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
    return PreviewUrlResponse.model_validate(media_url)


@router.get("/{course_id}/exercises", response_model=list[ExerciseResponse])
async def list_course_exercises(
    course_id: UUID,
    _user_id: Annotated[UUID, Depends(require_course_content_access)],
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
    deprecated=True,
    description=(
        "Deprecated: use GET /api/v1/media/exercise_video/{exercise_id}?parent_id={course_id} "
        "instead."
    ),
)
async def get_exercise_video_url(
    course_id: UUID,
    exercise_id: UUID,
    _user_id: Annotated[UUID, Depends(require_course_content_access)],
    media_service: Annotated[MediaUrlService, Depends(get_media_url_service)],
) -> VideoUrlResponse:
    """Return a temporary URL for exercise video playback."""
    try:
        media_url = await media_service.get_media_url(
            MediaResourceType.EXERCISE_VIDEO,
            str(exercise_id),
            parent_id=course_id,
        )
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

    return VideoUrlResponse.model_validate(media_url)
