"""JWT token service implementation."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from qigong_back.domain.features.users.exceptions import InvalidTokenError, TokenExpiredError
from qigong_back.domain.features.users.tokens import TokenService


class JwtTokenService(TokenService):
    """Create and verify user access tokens using PyJWT."""

    def __init__(
        self,
        secret: str,
        algorithm: str = "HS256",
        expires_hours: int = 24 * 365,
    ) -> None:
        """Initialize token service settings."""
        self._secret = secret
        self._algorithm = algorithm
        self._expires_hours = expires_hours

    def create_access_token(self, user_id: UUID) -> str:
        """Create a signed access token with user subject and expiration."""
        payload = {
            "sub": str(user_id),
            "exp": datetime.now(tz=UTC) + timedelta(hours=self._expires_hours),
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def verify_access_token(self, token: str) -> UUID:
        """Validate token and return encoded user id."""
        try:
            payload = jwt.decode(token, self._secret, algorithms=[self._algorithm])
            return UUID(str(payload["sub"]))
        except jwt.ExpiredSignatureError as error:
            raise TokenExpiredError from error
        except (jwt.InvalidTokenError, ValueError, KeyError, TypeError) as error:
            raise InvalidTokenError from error
