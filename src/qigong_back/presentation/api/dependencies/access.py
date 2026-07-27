"""Access-control dependencies for protected content endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status

from qigong_back.application.dependencies import get_course_service, get_subscription_service
from qigong_back.domain.features.courses.exceptions import CourseNotFoundError
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.subscriptions.exceptions import AccessDeniedError
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.presentation.api.dependencies.auth import get_current_user_id


async def require_content_access(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    subscription_service: Annotated[SubscriptionService, Depends(get_subscription_service)],
) -> UUID:
    """Ensure authenticated user can access paid content."""
    try:
        await subscription_service.check_access(user_id)
    except AccessDeniedError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Subscription required to access this content",
        ) from error
    return user_id


async def check_course_content_access(
    course_id: UUID,
    user_id: UUID,
    subscription_service: SubscriptionService,
    course_service: CourseService,
) -> None:
    """Raise HTTPException when the user cannot access paid course content."""
    try:
        course = await course_service.get_course(course_id)
    except CourseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found.",
        ) from error

    if course.is_free:
        return

    try:
        await subscription_service.check_access(user_id)
    except AccessDeniedError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Subscription required to access this content",
        ) from error


async def require_course_content_access(
    course_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    subscription_service: Annotated[SubscriptionService, Depends(get_subscription_service)],
    course_service: Annotated[CourseService, Depends(get_course_service)],
) -> UUID:
    """Ensure authenticated user can access course exercises and video."""
    await check_course_content_access(course_id, user_id, subscription_service, course_service)
    return user_id
