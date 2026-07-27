"""Single-exercise endpoint.

An exercise belongs to exactly one course, so this endpoint resolves the parent
course itself and gates on it — callers (the bot) need only carry the exercise
id, keeping Telegram ``callback_data`` within its 64-byte limit.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.application.dependencies import get_course_service, get_subscription_service
from qigong_back.domain.features.courses.exceptions import ExerciseNotFoundError
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.presentation.api.dependencies.access import check_course_content_access
from qigong_back.presentation.api.dependencies.auth import get_current_user_id
from qigong_back.presentation.api.schemas.courses import ExerciseResponse

router = APIRouter(prefix="/exercises", tags=["exercises"])


@router.get("/{exercise_id}", response_model=ExerciseResponse)
async def get_exercise(
    exercise_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    subscription_service: Annotated[SubscriptionService, Depends(get_subscription_service)],
    course_service: Annotated[CourseService, Depends(get_course_service)],
) -> ExerciseResponse:
    """Return a single exercise, gated by its course's access rules."""
    try:
        exercise = await course_service.get_exercise(exercise_id)
    except ExerciseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exercise not found.",
        ) from error
    await check_course_content_access(
        exercise.course_id,
        user_id,
        subscription_service,
        course_service,
    )
    return ExerciseResponse.model_validate(exercise)
