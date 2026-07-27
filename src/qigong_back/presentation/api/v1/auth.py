"""Authentication endpoints for trusted service clients."""

from typing import Annotated

from fastapi import APIRouter, Depends

from qigong_back.application.dependencies import get_user_service
from qigong_back.domain.features.users.services import UserService
from qigong_back.presentation.api.dependencies.bot_auth import require_bot
from qigong_back.presentation.api.schemas.users import TelegramAuthRequest, TelegramAuthResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/telegram",
    response_model=TelegramAuthResponse,
    dependencies=[Depends(require_bot)],
)
async def authenticate_telegram(
    body: TelegramAuthRequest,
    service: Annotated[UserService, Depends(get_user_service)],
) -> TelegramAuthResponse:
    """Register or restore a Telegram user and issue an access token.

    Called only by the trusted bot service (``X-Bot-Key``), which is the trust
    boundary that validates the Telegram identity before asserting it here.
    """
    result = await service.register_telegram(
        telegram_id=body.telegram_id,
        username=body.username,
        first_name=body.first_name,
    )
    return TelegramAuthResponse(user_id=result.user.id, access_token=result.access_token)
