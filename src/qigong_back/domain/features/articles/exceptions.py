"""Article domain exceptions."""


class ArticleNotFoundError(Exception):
    """Raised when an article does not exist."""


class ArticleImageNotFoundError(Exception):
    """Raised when an article does not have an image object."""
