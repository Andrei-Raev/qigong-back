"""Lesson domain exceptions."""


class LessonNotFoundError(Exception):
    """Raised when a lesson does not exist."""


class LessonVideoNotFoundError(Exception):
    """Raised when a lesson does not have a video object."""
