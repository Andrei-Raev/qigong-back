"""Legal document feature exceptions."""


class InvalidDocumentKeyError(Exception):
    """Raised when a document key is not one of the supported keys."""


class LegalDocumentNotFoundError(Exception):
    """Raised when no PDF has been uploaded for a document key."""
