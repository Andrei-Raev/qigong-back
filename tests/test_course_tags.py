"""Course tag endpoint tests."""

from fastapi import FastAPI
from httpx import AsyncClient
from test_courses import FakeCourseTagRepository, _make_course, _override_service

from qigong_back.application.dependencies import get_course_service, get_course_tag_service
from qigong_back.domain.features.course_tags.services import CourseTagService


async def test_list_course_tags_returns_sorted(app: FastAPI, client: AsyncClient) -> None:
    """Public list returns tags ordered by order_index."""
    app.dependency_overrides[get_course_tag_service] = lambda: CourseTagService(
        repo=FakeCourseTagRepository(),
    )

    response = await client.get("/api/v1/course-tags")

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == ["beginner", "free", "other"]
    assert body[0]["label"] == "Beginners"


async def test_list_courses_includes_tag(app: FastAPI, client: AsyncClient) -> None:
    """Each course in the public list includes nested tag."""
    course = _make_course(tag_id="beginner")
    app.dependency_overrides[get_course_service] = lambda: _override_service([course])

    response = await client.get("/api/v1/courses")

    assert response.status_code == 200
    assert response.json()[0]["tag"]["id"] == "beginner"
