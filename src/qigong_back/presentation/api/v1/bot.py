"""Bot service endpoints (X-Bot-Key trust boundary)."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from qigong_back.application.dependencies import (
    get_course_service,
    get_intro_video_service,
    get_notification_service,
)
from qigong_back.domain.features.courses.exceptions import ExerciseNotFoundError
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.intro.exceptions import IntroVideoNotConfiguredError
from qigong_back.domain.features.intro.services import IntroVideoService
from qigong_back.domain.features.notifications.services import NotificationService
from qigong_back.presentation.api.dependencies.bot_auth import require_bot
from qigong_back.presentation.api.schemas.bot import (
    IntroVideoResponse,
    SetTelegramFileIdRequest,
)
from qigong_back.presentation.api.schemas.notifications import (
    AcknowledgeNotificationsRequest,
    PendingNotificationResponse,
)

router = APIRouter(prefix="/bot", tags=["bot"], dependencies=[Depends(require_bot)])


@router.get("/intro", response_model=IntroVideoResponse)
async def get_intro(
    service: Annotated[IntroVideoService, Depends(get_intro_video_service)],
) -> IntroVideoResponse:
    """Return the intro teaser delivery payload (cached file id or mp4 URL)."""
    intro = await service.get_intro()
    return IntroVideoResponse.model_validate(intro)


@router.post("/intro/file-id", status_code=status.HTTP_204_NO_CONTENT)
async def set_intro_file_id(
    body: SetTelegramFileIdRequest,
    service: Annotated[IntroVideoService, Depends(get_intro_video_service)],
) -> Response:
    """Cache the Telegram file id for the intro video after first upload."""
    try:
        await service.set_telegram_file_id(body.telegram_file_id)
    except IntroVideoNotConfiguredError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Intro video is not configured",
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/exercises/{exercise_id}/file-id",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def set_exercise_file_id(
    exercise_id: UUID,
    body: SetTelegramFileIdRequest,
    service: Annotated[CourseService, Depends(get_course_service)],
) -> Response:
    """Cache the Telegram file id for an exercise video after first send."""
    try:
        await service.set_exercise_telegram_file_id(exercise_id, body.telegram_file_id)
    except ExerciseNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exercise not found.",
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/notifications/pending", response_model=list[PendingNotificationResponse])
async def list_pending_notifications(
    service: Annotated[NotificationService, Depends(get_notification_service)],
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[PendingNotificationResponse]:
    """Return pending notifications with resolved Telegram ids for delivery."""
    pending = await service.list_pending(limit)
    return [
        PendingNotificationResponse(
            id=item.id,
            telegram_id=item.telegram_id,
            type=item.type.value,
            payload=item.payload,
        )
        for item in pending
    ]


@router.post("/notifications/ack", status_code=status.HTTP_204_NO_CONTENT)
async def acknowledge_notifications(
    body: AcknowledgeNotificationsRequest,
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> Response:
    """Mark the given notifications as delivered."""
    await service.acknowledge(body.ids)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
