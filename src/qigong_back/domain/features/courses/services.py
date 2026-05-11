"""Business services for courses and exercises."""

from uuid import UUID

from qigong_back.domain.features.courses.entities import (
    Course,
    CoursePreviewUrl,
    Exercise,
    ExerciseVideoUrl,
)
from qigong_back.domain.features.courses.exceptions import (
    CourseNotFoundError,
    CoursePreviewNotFoundError,
    ExerciseNotFoundError,
    ExerciseVideoNotFoundError,
)
from qigong_back.domain.features.courses.repositories import (
    CourseRepository,
    ExerciseRepository,
)
from qigong_back.domain.features.courses.storage import ImageUrlSigner, VideoUrlSigner


class CourseService:
    """Course and exercise use cases."""

    def __init__(
        self,
        course_repo: CourseRepository,
        exercise_repo: ExerciseRepository,
        video_signer: VideoUrlSigner,
        image_signer: ImageUrlSigner,
        video_url_expires_seconds: int,
        image_url_expires_seconds: int,
    ) -> None:
        """Initialize service with repositories and URL signers."""
        self._course_repo = course_repo
        self._exercise_repo = exercise_repo
        self._video_signer = video_signer
        self._image_signer = image_signer
        self._video_url_expires_seconds = video_url_expires_seconds
        self._image_url_expires_seconds = image_url_expires_seconds

    async def list_courses(self) -> list[Course]:
        """Return courses sorted by their display order."""
        return await self._course_repo.list_courses()

    async def get_course(self, course_id: UUID) -> Course:
        """Return a course by id or raise if it does not exist."""
        course = await self._course_repo.get_course_by_id(course_id)
        if course is None:
            raise CourseNotFoundError
        return course

    async def get_course_preview_url(self, course_id: UUID) -> CoursePreviewUrl:
        """Return a temporary URL for a course preview image."""
        course = await self._course_repo.get_course_by_id(course_id)
        if course is None:
            raise CourseNotFoundError

        if course.preview_image_key is None:
            raise CoursePreviewNotFoundError

        url = self._image_signer.create_presigned_get_url(
            course.preview_image_key,
            self._image_url_expires_seconds,
        )
        return CoursePreviewUrl(url=url, expires_in=self._image_url_expires_seconds)

    async def list_exercises(self, course_id: UUID) -> list[Exercise]:
        """Return exercises of a course, raising if the course does not exist."""
        course = await self._course_repo.get_course_by_id(course_id)
        if course is None:
            raise CourseNotFoundError
        return await self._exercise_repo.list_exercises_by_course(course_id)

    async def get_exercise_video_url(
        self,
        course_id: UUID,
        exercise_id: UUID,
    ) -> ExerciseVideoUrl:
        """Return a temporary URL for an exercise video."""
        course = await self._course_repo.get_course_by_id(course_id)
        if course is None:
            raise CourseNotFoundError

        exercise = await self._exercise_repo.get_exercise_by_id(exercise_id)
        if exercise is None or exercise.course_id != course_id:
            raise ExerciseNotFoundError

        if exercise.video_object_key is None:
            raise ExerciseVideoNotFoundError

        url = self._video_signer.create_presigned_get_url(
            exercise.video_object_key,
            self._video_url_expires_seconds,
        )
        return ExerciseVideoUrl(url=url, expires_in=self._video_url_expires_seconds)
