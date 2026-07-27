"""Unified media URL resolution service."""

from uuid import UUID

from qigong_back.domain.features.articles.services import ArticleService
from qigong_back.domain.features.content_blocks.services import ContentBlockService
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.documents.services import LegalDocumentService
from qigong_back.domain.features.intro.services import IntroVideoService
from qigong_back.domain.features.media.entities import MediaResourceType, MediaUrl
from qigong_back.domain.features.media.exceptions import MediaParentIdRequiredError


class MediaUrlService:
    """Resolve presigned GET URLs for all supported media resource types."""

    def __init__(
        self,
        article_service: ArticleService,
        course_service: CourseService,
        content_block_service: ContentBlockService,
        document_service: LegalDocumentService,
        intro_service: IntroVideoService,
    ) -> None:
        """Initialize with feature services that own object key resolution."""
        self._article_service = article_service
        self._course_service = course_service
        self._content_block_service = content_block_service
        self._document_service = document_service
        self._intro_service = intro_service

    async def get_media_url(
        self,
        resource_type: MediaResourceType,
        resource_id: str,
        *,
        parent_id: UUID | None = None,
    ) -> MediaUrl:
        """Return a presigned URL for the given resource."""
        if resource_type is MediaResourceType.ARTICLE_IMAGE:
            return await self._article_image_url(resource_id)
        if resource_type is MediaResourceType.COURSE_PREVIEW:
            return await self._course_preview_url(resource_id)
        if resource_type is MediaResourceType.EXERCISE_VIDEO:
            return await self._exercise_video_url(resource_id, parent_id)
        if resource_type is MediaResourceType.CONTENT_BLOCK_IMAGE:
            return await self._content_block_image_url(resource_id)
        if resource_type is MediaResourceType.LEGAL_DOCUMENT:
            return await self._legal_document_url(resource_id)
        if resource_type is MediaResourceType.INTRO_VIDEO:
            return await self._intro_video_url()
        msg = f"Unsupported media resource type: {resource_type}"
        raise ValueError(msg)

    async def _article_image_url(self, resource_id: str) -> MediaUrl:
        article_id = UUID(resource_id)
        image = await self._article_service.get_article_image_url(article_id)
        return MediaUrl(url=image.url, expires_in=image.expires_in)

    async def _course_preview_url(self, resource_id: str) -> MediaUrl:
        course_id = UUID(resource_id)
        preview = await self._course_service.get_course_preview_url(course_id)
        return MediaUrl(url=preview.url, expires_in=preview.expires_in)

    async def _exercise_video_url(self, resource_id: str, parent_id: UUID | None) -> MediaUrl:
        if parent_id is None:
            raise MediaParentIdRequiredError(MediaResourceType.EXERCISE_VIDEO)
        exercise_id = UUID(resource_id)
        video = await self._course_service.get_exercise_video_url(parent_id, exercise_id)
        return MediaUrl(url=video.url, expires_in=video.expires_in)

    async def _content_block_image_url(self, resource_id: str) -> MediaUrl:
        image = await self._content_block_service.get_content_block_image_url(resource_id)
        return MediaUrl(url=image.url, expires_in=image.expires_in)

    async def _legal_document_url(self, resource_id: str) -> MediaUrl:
        return await self._document_service.get_media_url(resource_id)

    async def _intro_video_url(self) -> MediaUrl:
        return await self._intro_service.get_media_url()
