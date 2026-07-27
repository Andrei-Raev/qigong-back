"""Business services for course tags (read API over Directus)."""

from qigong_back.domain.features.course_tags.entities import CourseTag
from qigong_back.domain.features.course_tags.exceptions import CourseTagNotFoundError
from qigong_back.domain.features.course_tags.repositories import CourseTagRepository


class CourseTagService:
    """Course tag read use cases."""

    def __init__(self, repo: CourseTagRepository) -> None:
        """Initialize service with repository."""
        self._repo = repo

    async def list_tags(self) -> list[CourseTag]:
        """Return all course tags ordered for display."""
        return await self._repo.list_tags()

    async def get_tag(self, tag_id: str) -> CourseTag:
        """Return a tag by id or raise if it does not exist."""
        tag = await self._repo.get_by_id(tag_id)
        if tag is None:
            raise CourseTagNotFoundError
        return tag
