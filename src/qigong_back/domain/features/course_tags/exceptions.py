"""Course tag domain exceptions."""


class CourseTagNotFoundError(Exception):
    """Raised when a course tag does not exist."""


class CourseTagInUseError(Exception):
    """Raised when a course tag cannot be deleted because courses reference it."""
