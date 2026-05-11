"""Token service contract for user authentication."""

from typing import Protocol
from uuid import UUID


class TokenService(Protocol):
    """Contract for creating and verifying access tokens."""

    def create_access_token(self, user_id: UUID) -> str:
        """Create a signed access token for a user id."""

    def verify_access_token(self, token: str) -> UUID:
        """Verify access token and return the user id."""
