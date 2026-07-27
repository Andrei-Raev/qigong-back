"""Domain exceptions for the subscription feature."""


class SubscriptionNotFoundError(Exception):
    """Raised when a requested subscription does not exist."""


class SubscriptionExpiredError(Exception):
    """Raised when a subscription is not valid anymore."""


class AccessDeniedError(Exception):
    """Raised when a user has no valid subscription for content access."""
