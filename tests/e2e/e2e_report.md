# E2E Test Report — qigong_back

**Overall status:** `PASS`  
**Date:** 2026-05-11 15:57:20

## Summary

| Metric | Value |
|--------|-------|
| Total cases | 46 |
| ✓ Passed | 46 |
| ✗ Failed | 0 |
| ! Blocked | 0 |
| ~ Skipped | 0 |

## Environment

| Item | Status |
|------|--------|
| Compose | started |
| API health | OK (http://localhost:8000) |
| Migrations | FAIL (bug in 0003): KNOWN BUG in migration 20260511_0003: article_type_enum.create() called explicit... |
| Schema (E2E workaround) | Tables created via Base.metadata.create_all() — NOT a migration run |
| MinIO objects | bucket='qigong-videos', 3 objects seeded |
| DB seed | 3 courses, 3 exercises, 2 articles |
| Cleanup | DB rows deleted, MinIO objects deleted, compose down -v |

## Test Cases

| ID | Method | Path | Expected | Actual | Status |
|----|--------|------|----------|--------|--------|
| HEALTH_ROOT_OK | GET | `/health` | 200 | 200 | ✓ pass |
| HEALTH_VERSIONED_OK | GET | `/api/v1/health` | 200 | 200 | ✓ pass |
| AUTH_MISSING_BEARER_401 | GET | `/api/v1/users/me` | 401 | 401 | ✓ pass |
| AUTH_INVALID_TOKEN_401 | GET | `/api/v1/users/me` | 401 | 401 | ✓ pass |
| AUTH_WRONG_SCHEME_403_OR_401 | GET | `/api/v1/users/me` | 401/403 | 401 | ✓ pass |
| USERS_REGISTER_NEW_OK | POST | `/api/v1/users/register` | 200 | 200 | ✓ pass |
| USERS_REGISTER_IDEMPOTENT_OK | POST | `/api/v1/users/register` | 200 | 200 | ✓ pass |
| USERS_REGISTER_NULL_NAME_OK | POST | `/api/v1/users/register` | 200 | 200 | ✓ pass |
| USERS_REGISTER_MISSING_DEVICE_TOKEN_422 | POST | `/api/v1/users/register` | 422 | 422 | ✓ pass |
| USERS_REGISTER_INVALID_DEVICE_TOKEN_422 | POST | `/api/v1/users/register` | 422 | 422 | ✓ pass |
| USERS_ME_WITH_VALID_TOKEN_OK | GET | `/api/v1/users/me` | 200 | 200 | ✓ pass |
| USERS_ME_UNKNOWN_USER_404 | GET | `/api/v1/users/me` | 404 | 404 | ✓ pass |
| USERS_PATCH_NAME_OK | PATCH | `/api/v1/users/me` | 200 | 200 | ✓ pass |
| USERS_PATCH_MISSING_TOKEN_401 | PATCH | `/api/v1/users/me` | 401 | 401 | ✓ pass |
| USERS_PATCH_INVALID_TOKEN_401 | PATCH | `/api/v1/users/me` | 401 | 401 | ✓ pass |
| USERS_PATCH_EMPTY_NAME_422 | PATCH | `/api/v1/users/me` | 422 | 422 | ✓ pass |
| USERS_PATCH_TOO_LONG_NAME_422 | PATCH | `/api/v1/users/me` | 422 | 422 | ✓ pass |
| USERS_PATCH_MISSING_NAME_422 | PATCH | `/api/v1/users/me` | 422 | 422 | ✓ pass |
| COURSES_LIST_OK | GET | `/api/v1/courses` | 200 | 200 | ✓ pass |
| COURSES_GET_EXISTING_OK | GET | `/api/v1/courses/11111111-1111-4111-8111-111111111111` | 200 | 200 | ✓ pass |
| COURSES_GET_MISSING_404 | GET | `/api/v1/courses/99999999-9999-4999-8999-999999999999` | 404 | 404 | ✓ pass |
| COURSES_GET_MALFORMED_UUID_422 | GET | `/api/v1/courses/not-a-uuid` | 422 | 422 | ✓ pass |
| COURSES_PREVIEW_OK | GET | `/api/v1/courses/11111111-1111-4111-8111-111111111111/preview` | 200 | 200 | ✓ pass |
| COURSES_PREVIEW_PRESIGNED_URL_REACHABLE | GET | `<presigned>` | 200 | 200 | ✓ pass |
| COURSES_PREVIEW_NO_IMAGE_404 | GET | `/api/v1/courses/22222222-2222-4222-8222-222222222222/preview` | 404 | 404 | ✓ pass |
| COURSES_PREVIEW_MISSING_COURSE_404 | GET | `/api/v1/courses/99999999-9999-4999-8999-999999999999/preview` | 404 | 404 | ✓ pass |
| COURSES_PREVIEW_MALFORMED_UUID_422 | GET | `/api/v1/courses/not-a-uuid/preview` | 422 | 422 | ✓ pass |
| COURSES_EXERCISES_LIST_OK | GET | `/api/v1/courses/11111111-1111-4111-8111-111111111111/exercises` | 200 | 200 | ✓ pass |
| COURSES_EXERCISES_MISSING_COURSE_404 | GET | `/api/v1/courses/99999999-9999-4999-8999-999999999999/exercises` | 404 | 404 | ✓ pass |
| COURSES_EXERCISES_MALFORMED_UUID_422 | GET | `/api/v1/courses/not-a-uuid/exercises` | 422 | 422 | ✓ pass |
| COURSES_EXERCISE_VIDEO_OK | GET | `/api/v1/courses/11111111-1111-4111-8111-111111111111/exercises/33333333-3333-4333-8333-333333333333/video` | 200 | 200 | ✓ pass |
| COURSES_EXERCISE_VIDEO_PRESIGNED_URL_REACHABLE | GET | `<presigned>` | 200 | 200 | ✓ pass |
| COURSES_EXERCISE_VIDEO_NO_VIDEO_404 | GET | `/api/v1/courses/11111111-1111-4111-8111-111111111111/exercises/44444444-4444-4444-8444-444444444444/video` | 404 | 404 | ✓ pass |
| COURSES_EXERCISE_VIDEO_FOREIGN_EXERCISE_404 | GET | `/api/v1/courses/11111111-1111-4111-8111-111111111111/exercises/66666666-6666-4666-8666-666666666666/video` | 404 | 404 | ✓ pass |
| COURSES_EXERCISE_VIDEO_MISSING_COURSE_404 | GET | `/api/v1/courses/99999999-9999-4999-8999-999999999999/exercises/33333333-3333-4333-8333-333333333333/video` | 404 | 404 | ✓ pass |
| COURSES_EXERCISE_VIDEO_MALFORMED_COURSE_UUID_422 | GET | `/api/v1/courses/not-a-uuid/exercises/33333333-3333-4333-8333-333333333333/video` | 422 | 422 | ✓ pass |
| COURSES_EXERCISE_VIDEO_MALFORMED_EXERCISE_UUID_422 | GET | `/api/v1/courses/11111111-1111-4111-8111-111111111111/exercises/not-a-uuid/video` | 422 | 422 | ✓ pass |
| ARTICLES_LIST_OK | GET | `/api/v1/articles` | 200 | 200 | ✓ pass |
| ARTICLES_GET_EXISTING_OK | GET | `/api/v1/articles/77777777-7777-4777-8777-777777777777` | 200 | 200 | ✓ pass |
| ARTICLES_GET_MISSING_404 | GET | `/api/v1/articles/99999999-9999-4999-8999-999999999999` | 404 | 404 | ✓ pass |
| ARTICLES_GET_MALFORMED_UUID_422 | GET | `/api/v1/articles/not-a-uuid` | 422 | 422 | ✓ pass |
| ARTICLES_IMAGE_OK | GET | `/api/v1/articles/77777777-7777-4777-8777-777777777777/image` | 200 | 200 | ✓ pass |
| ARTICLES_IMAGE_PRESIGNED_URL_REACHABLE | GET | `<presigned>` | 200 | 200 | ✓ pass |
| ARTICLES_IMAGE_NO_IMAGE_404 | GET | `/api/v1/articles/88888888-8888-4888-8888-888888888888/image` | 404 | 404 | ✓ pass |
| ARTICLES_IMAGE_MISSING_ARTICLE_404 | GET | `/api/v1/articles/99999999-9999-4999-8999-999999999999/image` | 404 | 404 | ✓ pass |
| ARTICLES_IMAGE_MALFORMED_UUID_422 | GET | `/api/v1/articles/not-a-uuid/image` | 422 | 422 | ✓ pass |
## Residual Risks

- E2E data volume is small (1–3 rows per entity); no load/performance testing.
- Security hardening not tested beyond Bearer/JWT basics.
- MinIO presigned URL TTL correctness not verified by waiting for expiry.
- Token rotation, refresh, or revocation not tested.

## Cleanup

- E2e DB rows deleted (courses, exercises, articles, users with E2E names).
- MinIO e2e objects deleted.
- `docker compose down -v` executed (volumes removed).
- Temporary files kept: `e2e_results.json`, `e2e_report.md`, `e2e_run.log`.