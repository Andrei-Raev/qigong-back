"""Authentication dependencies for API routes."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from qigong_back.application.dependencies import get_token_service
from qigong_back.domain.features.users.exceptions import InvalidTokenError, TokenExpiredError
from qigong_back.domain.features.users.tokens import TokenService

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    token_service: Annotated[TokenService, Depends(get_token_service)],
) -> UUID:
    """Return authenticated user id or raise 401."""
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        return token_service.verify_access_token(credentials.credentials)
    except TokenExpiredError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
        ) from error
    except InvalidTokenError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        ) from error


async def get_optional_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    token_service: Annotated[TokenService, Depends(get_token_service)],
) -> UUID | None:
    """Return authenticated user id or None for invalid and missing tokens."""
    if credentials is None:
        return None
    try:
        return token_service.verify_access_token(credentials.credentials)
    except TokenExpiredError:
        return None
    except InvalidTokenError:
        return None
