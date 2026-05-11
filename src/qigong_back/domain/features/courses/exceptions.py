"""Course and exercise domain exceptions."""


class CourseNotFoundError(Exception):
    """Raised when a course does not exist."""


class CoursePreviewNotFoundError(Exception):
    """Raised when a course does not have a preview image."""


class ExerciseNotFoundError(Exception):
    """Raised when an exercise does not exist."""


class ExerciseVideoNotFoundError(Exception):
    """Raised when an exercise does not have a video object."""
