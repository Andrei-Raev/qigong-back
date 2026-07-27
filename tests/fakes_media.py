"""Shared fakes for unified media URL tests."""

from qigong_back.domain.features.articles.entities import Article
from qigong_back.domain.features.articles.services import ArticleService
from qigong_back.domain.features.content_blocks.entities import ContentBlock
from qigong_back.domain.features.content_blocks.services import ContentBlockService
from qigong_back.domain.features.courses.entities import Course, Exercise
from qigong_back.domain.features.courses.services import CourseService
from qigong_back.domain.features.intro.entities import IntroVideo
from qigong_back.domain.features.media.services import MediaUrlService


def media_url_service(
    *,
    articles: list[Article] | None = None,
    courses: list[Course] | None = None,
    exercises: list[Exercise] | None = None,
    blocks: dict[str, ContentBlock] | None = None,
    block_media: dict[str, str] | None = None,
    documents: dict[str, str] | None = None,
    intro: IntroVideo | None = None,
) -> MediaUrlService:
    """Build MediaUrlService with in-memory fakes."""
    from fakes_documents import document_service, intro_service
    from test_articles import FakeArticleRepository
    from test_articles import FakeUrlSigner as ArticleFakeSigner
    from test_content_blocks import FakeContentBlockRepository
    from test_content_blocks import FakeUrlSigner as BlockFakeSigner
    from test_courses import FakeCourseRepository, FakeExerciseRepository
    from test_courses import FakeUrlSigner as CourseFakeSigner

    signer = ArticleFakeSigner()
    article_service = ArticleService(
        repo=FakeArticleRepository(articles or []),
        image_signer=signer,
        image_url_expires_seconds=900,
    )
    course_signer = CourseFakeSigner()
    course_service = CourseService(
        course_repo=FakeCourseRepository(courses or []),
        exercise_repo=FakeExerciseRepository(exercises or []),
        video_signer=course_signer,
        image_signer=course_signer,
        video_url_expires_seconds=900,
        image_url_expires_seconds=900,
    )
    content_block_service = ContentBlockService(
        repo=FakeContentBlockRepository(blocks or {}, block_media or {}),
        image_signer=BlockFakeSigner(),
        image_url_expires_seconds=900,
    )
    return MediaUrlService(
        article_service=article_service,
        course_service=course_service,
        content_block_service=content_block_service,
        document_service=document_service(documents),
        intro_service=intro_service(intro),
    )
