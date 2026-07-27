"""Unified media URL endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from qigong_back.application.dependencies import (
    get_course_service,
    get_media_url_service,
    get_subscription_service,
)
from qigong_back.domain.features.articles.exceptions import (
    ArticleImageNotFoundError,
    ArticleNotFoundError,
)
from qigong_back.domain.features.content_blocks.exceptions import (
    ContentBlockImageNotFoundError,
    ContentBlockNotFoundError,
)
from qigong_back.domain.features.courses.exceptions import (
    CourseNotFoundError,
    CoursePreviewNotFoundError,
    ExerciseNotFoundError,
    ExerciseVideoNotFoundError,
)
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.media.entities import MediaResourceType
from qigong_back.domain.features.media.exceptions import MediaParentIdRequiredError
from qigong_back.domain.features.media.services import MediaUrlService
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.presentation.api.dependencies.access import check_course_content_access
from qigong_back.presentation.api.dependencies.auth import get_optional_user_id
from qigong_back.presentation.api.schemas.media import MediaUrlResponse

router = APIRouter(prefix="/media", tags=["media"])


def _parse_resource_type(resource_type: str) -> MediaResourceType:
    try:
        return MediaResourceType(resource_type)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Unknown resource_type: {resource_type}",
        ) from error


async def _resolve_exercise_course_id(
    resource_id: str,
    course_service: CourseService,
) -> UUID:
    """Return the parent course id of an exercise, raising HTTP errors on miss."""
    try:
        exercise_id = UUID(resource_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid exercise id",
        ) from error
    try:
        exercise = await course_service.get_exercise(exercise_id)
    except ExerciseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exercise not found.",
        ) from error
    return exercise.course_id


@router.get("/{resource_type}/{resource_id}", response_model=MediaUrlResponse)
async def get_media_url(
    resource_type: str,
    resource_id: str,
    service: Annotated[MediaUrlService, Depends(get_media_url_service)],
    subscription_service: Annotated[SubscriptionService, Depends(get_subscription_service)],
    course_service: Annotated[CourseService, Depends(get_course_service)],
    parent_id: UUID | None = Query(default=None),
    user_id: Annotated[UUID | None, Depends(get_optional_user_id)] = None,
) -> MediaUrlResponse:
    """Return a temporary presigned URL for a media resource."""
    parsed_type = _parse_resource_type(resource_type)

    if parsed_type is MediaResourceType.EXERCISE_VIDEO:
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
            )
        if parent_id is None:
            # An exercise belongs to exactly one course, so the parent course is
            # derivable from the exercise id — callers need not carry it.
            parent_id = await _resolve_exercise_course_id(resource_id, course_service)
        await check_course_content_access(parent_id, user_id, subscription_service, course_service)

    try:
        media_url = await service.get_media_url(
            parsed_type,
            resource_id,
            parent_id=parent_id,
        )
    except MediaParentIdRequiredError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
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
    except ContentBlockNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content block not found",
        ) from error
    except ContentBlockImageNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content block image not found",
        ) from error

    return MediaUrlResponse.model_validate(media_url)
