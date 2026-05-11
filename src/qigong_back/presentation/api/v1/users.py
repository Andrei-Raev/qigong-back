"""User profile endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.application.dependencies import get_user_service
from qigong_back.domain.features.users.exceptions import UserNotFoundError
from qigong_back.domain.features.users.services import UserService
from qigong_back.presentation.api.dependencies.auth import get_current_user_id
from qigong_back.presentation.api.schemas.users import (
    RegisterRequest,
    RegisterResponse,
    UpdateProfileRequest,
    UserProfileResponse,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/register", response_model=RegisterResponse)
async def register(
    body: RegisterRequest,
    service: Annotated[UserService, Depends(get_user_service)],
) -> RegisterResponse:
    """Register or restore user by device token."""
    result = await service.register(device_token=body.device_token, name=body.name)
    return RegisterResponse(
        user_id=result.user.id,
        access_token=result.access_token,
        name=result.user.name,
    )


@router.get("/me", response_model=UserProfileResponse)
async def get_me(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[UserService, Depends(get_user_service)],
) -> UserProfileResponse:
    """Return profile of authenticated user."""
    try:
        user = await service.get_current_user(user_id)
    except UserNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        ) from error
    return UserProfileResponse.model_validate(user)


@router.patch("/me", response_model=UserProfileResponse)
async def patch_me(
    body: UpdateProfileRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[UserService, Depends(get_user_service)],
) -> UserProfileResponse:
    """Update profile of authenticated user."""
    try:
        user = await service.update_name(user_id=user_id, name=body.name)
    except UserNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        ) from error
    return UserProfileResponse.model_validate(user)
