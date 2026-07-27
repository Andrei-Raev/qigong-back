"""User profile endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from qigong_back.application.dependencies import get_subscription_service, get_user_service
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.domain.features.users.exceptions import UserNotFoundError
from qigong_back.domain.features.users.services import UserService
from qigong_back.presentation.api.dependencies.auth import get_current_user_id
from qigong_back.presentation.api.schemas.subscriptions import (
    NoSubscriptionResponse,
    UserSubscriptionResponse,
)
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


@router.get(
    "/me/subscription",
    response_model=UserSubscriptionResponse | NoSubscriptionResponse,
)
async def get_my_subscription(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    subscription_service: Annotated[SubscriptionService, Depends(get_subscription_service)],
) -> UserSubscriptionResponse | NoSubscriptionResponse:
    """Return current authenticated user subscription details."""
    subscription = await subscription_service.get_user_subscription(user_id)
    if subscription is None:
        return NoSubscriptionResponse(all_free_mode=subscription_service.all_free_mode)
    return UserSubscriptionResponse(
        plan_type=subscription.plan_type.value,
        started_at=subscription.started_at,
        expires_at=subscription.expires_at,
        is_valid=subscription.is_valid,
        auto_renew=subscription.auto_renew,
    )


@router.delete("/me/subscription", response_model=UserSubscriptionResponse)
async def cancel_my_subscription(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    subscription_service: Annotated[SubscriptionService, Depends(get_subscription_service)],
) -> UserSubscriptionResponse:
    """Cancel auto-renew on the user's active subscription.

    Access stays valid until ``expires_at``; only future renewal is stopped.
    Idempotent. Returns 404 when the user has no active subscription.
    """
    subscription = await subscription_service.cancel_subscription(user_id)
    if subscription is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription",
        )
    return UserSubscriptionResponse(
        plan_type=subscription.plan_type.value,
        started_at=subscription.started_at,
        expires_at=subscription.expires_at,
        is_valid=subscription.is_valid,
        auto_renew=subscription.auto_renew,
    )


@router.post("/me/consent", response_model=UserProfileResponse)
async def accept_consent(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[UserService, Depends(get_user_service)],
) -> UserProfileResponse:
    """Record the authenticated user's legal consent (idempotent)."""
    try:
        user = await service.accept_consent(user_id)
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
