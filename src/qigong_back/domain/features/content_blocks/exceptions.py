"""Content block domain exceptions."""


class ContentBlockNotFoundError(Exception):
    """Raised when a content block does not exist."""


class ContentBlockImageNotFoundError(Exception):
    """Raised when a content block has no attached image."""
