"""Repository contracts for the course tags feature (read-only over Directus)."""

from typing import Protocol

from qigong_back.domain.features.course_tags.entities import CourseTag


class CourseTagRepository(Protocol):
    """Read contract for course tags."""

    async def list_tags(self) -> list[CourseTag]:
        """Return all tags ordered for display."""

    async def get_by_id(self, tag_id: str) -> CourseTag | None:
        """Return a tag by id if it exists."""
