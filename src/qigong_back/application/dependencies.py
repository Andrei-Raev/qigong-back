"""Dependency wiring between presentation, domain and infrastructure."""

from collections.abc import AsyncIterator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.articles.services import ArticleService
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.users.services import UserService
from qigong_back.domain.features.users.tokens import TokenService
from qigong_back.infra.auth import JwtTokenService
from qigong_back.infra.config import get_settings
from qigong_back.infra.db.repositories.articles import SqlAlchemyArticleRepository
from qigong_back.infra.db.repositories.courses import (
    SqlAlchemyCourseRepository,
    SqlAlchemyExerciseRepository,
)
from qigong_back.infra.db.repositories.users import SqlAlchemyUserRepository
from qigong_back.infra.db.session import get_db_session
from qigong_back.infra.storage import S3PresignedUrlClient


async def get_course_service() -> AsyncIterator[CourseService]:
    """Build a course service with infrastructure repository implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        course_repo = SqlAlchemyCourseRepository(session)
        exercise_repo = SqlAlchemyExerciseRepository(session)
        yield CourseService(
            course_repo=course_repo,
            exercise_repo=exercise_repo,
            video_signer=signer,
            image_signer=signer,
            video_url_expires_seconds=settings.storage.video_url_expires_seconds,
            image_url_expires_seconds=settings.storage.video_url_expires_seconds,
        )


async def get_article_service() -> AsyncIterator[ArticleService]:
    """Build an article service with infrastructure repository implementations."""
    settings = get_settings()
    signer = S3PresignedUrlClient(settings.storage)
    async for session in get_db_session():
        repo = SqlAlchemyArticleRepository(session)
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
