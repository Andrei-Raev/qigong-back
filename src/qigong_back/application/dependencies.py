"""Dependency wiring between presentation, domain and infrastructure."""

from collections.abc import AsyncIterator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.articles.services import ArticleService
from qigong_back.domain.features.content_blocks.services import ContentBlockService
from qigong_back.domain.features.course_tags.services import CourseTagService
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.documents.services import LegalDocumentService
from qigong_back.domain.features.intro.services import IntroVideoService
from qigong_back.domain.features.media.services import MediaUrlService
from qigong_back.domain.features.notifications.services import NotificationService
from qigong_back.domain.features.subscriptions.services import SubscriptionService
from qigong_back.domain.features.users.services import UserService
from qigong_back.domain.features.users.tokens import TokenService
from qigong_back.infra.auth import JwtTokenService
from qigong_back.infra.config import get_settings
from qigong_back.infra.db.repositories.articles import SqlAlchemyArticleRepository
from qigong_back.infra.db.repositories.cms_files import DirectusFileKeyResolver
from qigong_back.infra.db.repositories.content_blocks import SqlAlchemyContentBlockRepository
from qigong_back.infra.db.repositories.course_tags import SqlAlchemyCourseTagRepository
from qigong_back.infra.db.repositories.courses import (
    SqlAlchemyCourseRepository,
    SqlAlchemyExerciseRepository,
)
from qigong_back.infra.db.repositories.documents import SqlAlchemyLegalDocumentRepository
from qigong_back.infra.db.repositories.intro_video import SqlAlchemyIntroVideoRepository
from qigong_back.infra.db.repositories.notifications import (
    SqlAlchemyNotificationRepository,
    SqlAlchemySubscriberRepository,
)
from qigong_back.infra.db.repositories.subscriptions import SqlAlchemySubscriptionRepository
from qigong_back.infra.db.repositories.users import SqlAlchemyUserRepository
from qigong_back.infra.db.session import get_db_session
from qigong_back.infra.storage import S3PresignedUrlClient


def _file_resolver(session: AsyncSession) -> DirectusFileKeyResolver:
    """Build the Directus file-key resolver from storage settings."""
    return DirectusFileKeyResolver(session, get_settings().storage.storage_root)


async def get_course_tag_service() -> AsyncIterator[CourseTagService]:
    """Build a course tag service with infrastructure repository implementations."""
    async for session in get_db_session():
        repo = SqlAlchemyCourseTagRepository(session)
        yield CourseTagService(repo=repo)


async def get_course_service() -> AsyncIterator[CourseService]:
    """Build a course service with infrastructure repository implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        files = _file_resolver(session)
        yield CourseService(
            course_repo=SqlAlchemyCourseRepository(session, files),
            exercise_repo=SqlAlchemyExerciseRepository(session, files),
            video_signer=signer,
            image_signer=signer,
            video_url_expires_seconds=settings.storage.video_url_expires_seconds,
            image_url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_content_block_service() -> AsyncIterator[ContentBlockService]:
    """Build a content block service with infrastructure repository implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        repo = SqlAlchemyContentBlockRepository(session, _file_resolver(session))
        yield ContentBlockService(
            repo=repo,
            image_signer=signer,
            image_url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_legal_document_service() -> AsyncIterator[LegalDocumentService]:
    """Build a legal document service with infrastructure implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        repo = SqlAlchemyLegalDocumentRepository(session, _file_resolver(session))
        yield LegalDocumentService(
            repo=repo,
            url_signer=signer,
            url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_intro_video_service() -> AsyncIterator[IntroVideoService]:
    """Build an intro video service with infrastructure implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        repo = SqlAlchemyIntroVideoRepository(session, _file_resolver(session))
        yield IntroVideoService(
            repo=repo,
            url_signer=signer,
            url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_media_url_service() -> AsyncIterator[MediaUrlService]:
    """Build unified media URL service delegating to feature services."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    expires = settings.storage.video_url_expires_seconds
    async for session in get_db_session():
        files = _file_resolver(session)
        article_service = ArticleService(
            repo=SqlAlchemyArticleRepository(session, files),
            image_signer=signer,
            image_url_expires_seconds=expires,
        )
        course_service = CourseService(
            course_repo=SqlAlchemyCourseRepository(session, files),
            exercise_repo=SqlAlchemyExerciseRepository(session, files),
            video_signer=signer,
            image_signer=signer,
            video_url_expires_seconds=expires,
            image_url_expires_seconds=expires,
        )
        content_block_service = ContentBlockService(
            repo=SqlAlchemyContentBlockRepository(session, files),
            image_signer=signer,
            image_url_expires_seconds=expires,
        )
        document_service = LegalDocumentService(
            repo=SqlAlchemyLegalDocumentRepository(session, files),
            url_signer=signer,
            url_expires_seconds=expires,
        )
        intro_service = IntroVideoService(
            repo=SqlAlchemyIntroVideoRepository(session, files),
            url_signer=signer,
            url_expires_seconds=expires,
        )
        yield MediaUrlService(
            article_service=article_service,
            course_service=course_service,
            content_block_service=content_block_service,
            document_service=document_service,
            intro_service=intro_service,
        )


async def get_article_service() -> AsyncIterator[ArticleService]:
    """Build an article service with infrastructure repository implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        repo = SqlAlchemyArticleRepository(session, _file_resolver(session))
        yield ArticleService(
            repo=repo,
            image_signer=signer,
            image_url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_session() -> AsyncIterator[AsyncSession]:
    """Expose DB session to presentation when low-level access is unavoidable."""
    async for session in get_db_session():
        yield session


def get_token_service() -> TokenService:
    """Build token service from authentication settings."""
    settings = get_settings()
    return JwtTokenService(
        secret=settings.auth.jwt_secret,
        algorithm=settings.auth.jwt_algorithm,
        expires_hours=settings.auth.jwt_expires_hours,
    )


async def get_user_service(
    token_service: TokenService = Depends(get_token_service),
) -> AsyncIterator[UserService]:
    """Build user service with SQLAlchemy repository implementation."""
    async for session in get_db_session():
        repo = SqlAlchemyUserRepository(session)
        yield UserService(repo=repo, token_service=token_service)


async def get_subscription_service() -> AsyncIterator[SubscriptionService]:
    """Build subscription service with SQLAlchemy repository implementation."""
    settings = get_settings()
    async for session in get_db_session():
        repo = SqlAlchemySubscriptionRepository(session)
        yield SubscriptionService(
            repo=repo,
            all_free_mode=settings.subscription.all_free_mode,
        )


async def get_notification_service() -> AsyncIterator[NotificationService]:
    """Build notification service with SQLAlchemy repository implementations."""
    async for session in get_db_session():
        yield NotificationService(
            repo=SqlAlchemyNotificationRepository(session),
            subscriber_repo=SqlAlchemySubscriberRepository(session),
        )
