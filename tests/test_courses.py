"""Course endpoint tests."""

from uuid import UUID, uuid4

from fastapi import FastAPI
from httpx import AsyncClient

from qigong_back.application.dependencies import get_course_service
from qigong_back.domain.features.courses.entities import Course, Exercise
from qigong_back.domain.features.courses.services import CourseService

COURSE_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
OTHER_COURSE_ID = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
EXERCISE_ID = UUID("11111111-1111-1111-1111-111111111111")


def _make_course(
    *,
    course_id: UUID = COURSE_ID,
    title: str = "Neck and Shoulders",
    preview_image_key: str | None = "previews/neck.jpg",
    exercise_count: int = 2,
) -> Course:
    """Build a course entity for tests."""
    return Course(
        id=course_id,
        title=title,
        description="A course to relax the neck and shoulders.",
        for_whom="For people who spend a lot of time at a desk.",
        how_to_practice="Perform the exercises gently and without jerks.",
        is_free=True,
        preview_image_key=preview_image_key,
        exercise_count=exercise_count,
    )


def _make_exercise(
    *,
    exercise_id: UUID = EXERCISE_ID,
    course_id: UUID = COURSE_ID,
    video_object_key: str | None = "videos/exercise-1.mp4",
    order_index: int = 1,
) -> Exercise:
    """Build an exercise entity for tests."""
    return Exercise(
        id=exercise_id,
        course_id=course_id,
        title="Head tilts",
        description="Tilt your head gently to the left and right.",
        repetitions="8-10 reps",
        order_index=order_index,
        video_object_key=video_object_key,
    )


class FakeCourseRepository:
    """In-memory course repository for API tests."""

    def __init__(self, courses: list[Course]) -> None:
        """Initialize repository with a list of courses."""
        self._courses = courses

    async def list_courses(self) -> list[Course]:
        """Return configured courses."""
        return list(self._courses)

    async def get_course_by_id(self, course_id: UUID) -> Course | None:
        """Return the matching course or None."""
        for course in self._courses:
            if course.id == course_id:
                return course
        return None


class FakeExerciseRepository:
    """In-memory exercise repository for API tests."""

    def __init__(self, exercises: list[Exercise]) -> None:
        """Initialize repository with a list of exercises."""
        self._exercises = exercises

    async def list_exercises_by_course(self, course_id: UUID) -> list[Exercise]:
        """Return exercises belonging to a course."""
        return [exercise for exercise in self._exercises if exercise.course_id == course_id]

    async def get_exercise_by_id(self, exercise_id: UUID) -> Exercise | None:
        """Return the matching exercise or None."""
        for exercise in self._exercises:
            if exercise.id == exercise_id:
                return exercise
        return None


class FakeUrlSigner:
    """Fake URL signer for API tests."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        """Return a deterministic fake URL."""
        return f"https://storage.local/{object_key}?expires={expires_in}"


def _override_service(
    courses: list[Course],
    exercises: list[Exercise] | None = None,
) -> CourseService:
    """Build a course service with fake dependencies."""
    signer = FakeUrlSigner()
    return CourseService(
        course_repo=FakeCourseRepository(courses),
        exercise_repo=FakeExerciseRepository(exercises or []),
        video_signer=signer,
        image_signer=signer,
        video_url_expires_seconds=900,
        image_url_expires_seconds=900,
    )


async def test_list_courses_returns_courses(app: FastAPI, client: AsyncClient) -> None:
    """List endpoint should return all available courses."""
    course = _make_course()
    app.dependency_overrides[get_course_service] = lambda: _override_service([course])

    response = await client.get("/api/v1/courses")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["id"] == str(COURSE_ID)
    assert body[0]["has_preview"] is True
    assert body[0]["exercise_count"] == 2
    assert "preview_image_key" not in body[0]


async def test_get_course_returns_course(app: FastAPI, client: AsyncClient) -> None:
    """Detail endpoint should return a single course."""
    course = _make_course()
    app.dependency_overrides[get_course_service] = lambda: _override_service([course])

    response = await client.get(f"/api/v1/courses/{COURSE_ID}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(COURSE_ID)
    assert body["title"] == "Neck and Shoulders"


async def test_get_course_returns_404_when_missing(app: FastAPI, client: AsyncClient) -> None:
    """Detail endpoint should return 404 for an unknown course."""
    app.dependency_overrides[get_course_service] = lambda: _override_service([])

    response = await client.get(f"/api/v1/courses/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Course not found."}


async def test_get_course_preview_returns_presigned_url(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Preview endpoint should return a presigned URL."""
    course = _make_course(preview_image_key="previews/neck.jpg")
    app.dependency_overrides[get_course_service] = lambda: _override_service([course])

    response = await client.get(f"/api/v1/courses/{COURSE_ID}/preview")

    assert response.status_code == 200
    assert response.json() == {
        "url": "https://storage.local/previews/neck.jpg?expires=900",
        "expires_in": 900,
    }


async def test_get_course_preview_returns_404_without_image(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Preview endpoint should return 404 when no preview is attached."""
    course = _make_course(preview_image_key=None)
    app.dependency_overrides[get_course_service] = lambda: _override_service([course])

    response = await client.get(f"/api/v1/courses/{COURSE_ID}/preview")

    assert response.status_code == 404
    assert response.json() == {"detail": "Course preview not found."}


async def test_list_exercises_returns_course_exercises(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Exercise list should return only exercises belonging to the course."""
    course = _make_course()
    other_course = _make_course(course_id=OTHER_COURSE_ID, exercise_count=1)
    exercises = [
        _make_exercise(exercise_id=uuid4(), course_id=COURSE_ID, order_index=1),
        _make_exercise(exercise_id=uuid4(), course_id=OTHER_COURSE_ID, order_index=1),
    ]
    app.dependency_overrides[get_course_service] = lambda: _override_service(
        [course, other_course],
        exercises,
    )

    response = await client.get(f"/api/v1/courses/{COURSE_ID}/exercises")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["course_id"] == str(COURSE_ID)
    assert body[0]["has_video"] is True
    assert "video_object_key" not in body[0]


async def test_list_exercises_returns_404_when_course_missing(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Exercise list should return 404 when the course does not exist."""
    app.dependency_overrides[get_course_service] = lambda: _override_service([])

    response = await client.get(f"/api/v1/courses/{uuid4()}/exercises")

    assert response.status_code == 404
    assert response.json() == {"detail": "Course not found."}


async def test_exercise_video_endpoint_returns_presigned_url(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Exercise video endpoint should return a presigned URL."""
    course = _make_course()
    exercise = _make_exercise(video_object_key="videos/exercise-1.mp4")
    app.dependency_overrides[get_course_service] = lambda: _override_service([course], [exercise])

    response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises/{EXERCISE_ID}/video",
    )

    assert response.status_code == 200
    assert response.json() == {
        "url": "https://storage.local/videos/exercise-1.mp4?expires=900",
        "expires_in": 900,
    }


async def test_exercise_video_endpoint_returns_404_without_video(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Exercise video endpoint should return 404 when no video is attached."""
    course = _make_course()
    exercise = _make_exercise(video_object_key=None)
    app.dependency_overrides[get_course_service] = lambda: _override_service([course], [exercise])

    response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises/{EXERCISE_ID}/video",
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Exercise video not found."}


async def test_exercise_video_endpoint_returns_404_when_course_missing(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Exercise video endpoint should return 404 when the course is missing."""
    app.dependency_overrides[get_course_service] = lambda: _override_service([])

    response = await client.get(
        f"/api/v1/courses/{uuid4()}/exercises/{EXERCISE_ID}/video",
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Course not found."}


async def test_exercise_video_endpoint_returns_404_when_exercise_in_other_course(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    """Exercise video endpoint should return 404 when the exercise belongs to another course."""
    course = _make_course()
    other_exercise = _make_exercise(course_id=OTHER_COURSE_ID)
    app.dependency_overrides[get_course_service] = lambda: _override_service(
        [course],
        [other_exercise],
    )

    response = await client.get(
        f"/api/v1/courses/{COURSE_ID}/exercises/{EXERCISE_ID}/video",
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Exercise not found."}
