"""User feature domain exceptions."""


class UserNotFoundError(Exception):
    """Raised when a user does not exist."""


class UserAlreadyExistsError(Exception):
    """Raised when a user with the same device token already exists."""


class InvalidTokenError(Exception):
    """Raised when an access token is malformed or invalid."""


class TokenExpiredError(Exception):
    """Raised when an access token has expired."""
