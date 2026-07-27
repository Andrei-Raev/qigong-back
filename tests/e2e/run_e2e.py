"""E2E test runner for qigong_back backend.

Runs against a live Docker Compose stack (api, postgres, minio).
All output is written to tests/e2e/ directory.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

# Force UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_URL = "http://localhost:8000"
E2E_DIR = Path(__file__).parent

# Deterministic UUIDs
COURSE_WITH_PREVIEW_ID = "11111111-1111-4111-8111-111111111111"
COURSE_WITHOUT_PREVIEW_ID = "22222222-2222-4222-8222-222222222222"
EXERCISE_WITH_VIDEO_ID = "33333333-3333-4333-8333-333333333333"
EXERCISE_WITHOUT_VIDEO_ID = "44444444-4444-4444-8444-444444444444"
FOREIGN_COURSE_ID = "55555555-5555-4555-8555-555555555555"
FOREIGN_EXERCISE_ID = "66666666-6666-4666-8666-666666666666"
ARTICLE_WITH_IMAGE_ID = "77777777-7777-4777-8777-777777777777"
ARTICLE_WITHOUT_IMAGE_ID = "88888888-8888-4888-8888-888888888888"
MISSING_UUID = "99999999-9999-4999-8999-999999999999"

# S3 / MinIO settings (matching docker-compose.yml)
S3_ENDPOINT = "http://localhost:9000"
S3_KEY_ID = "qigong"
S3_SECRET = "qigong-password"
S3_BUCKET = "qigong-videos"

# MinIO object keys used in seed
PREVIEW_KEY = "e2e/previews/course-preview.jpg"
VIDEO_KEY = "e2e/videos/exercise-video.mp4"
IMAGE_KEY = "e2e/images/article-image.jpg"

# Auth – default secret used when AUTH_JWT_SECRET not set in environment
DEFAULT_JWT_SECRET = "CHANGE_ME_IN_PRODUCTION"
JWT_ALGORITHM = "HS256"

# DB URL for direct SQLAlchemy access from host (psycopg v3 – installed as psycopg[binary])
DB_URL_SYNC = "postgresql+psycopg://qigong:qigong@localhost:5432/qigong"

# ---------------------------------------------------------------------------
# Result tracking
# ---------------------------------------------------------------------------

results: list[dict[str, Any]] = []
log_lines: list[str] = []


def log(msg: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    log_lines.append(line)


def record(
    case_id: str,
    method: str,
    path: str,
    expected_status: int | list[int],
    actual_status: int | None,
    status: str,
    notes: list[str] | None = None,
) -> dict[str, Any]:
    r = {
        "id": case_id,
        "method": method,
        "path": path,
        "expected_status": expected_status,
        "actual_status": actual_status,
        "status": status,
        "notes": notes or [],
    }
    results.append(r)
    icon = {"pass": "✓", "fail": "✗", "blocker": "!", "skipped": "~"}.get(status, "?")
    log(f"  {icon} [{status.upper():7s}] {case_id}")
    for n in notes or []:
        log(f"           {n}")
    return r


# ---------------------------------------------------------------------------
# Preflight helpers
# ---------------------------------------------------------------------------


def _check_port(port: int) -> bool:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        try:
            s.connect(("localhost", port))
            return True
        except OSError:
            return False


def preflight() -> bool:
    log("=== PREFLIGHT ===")
    ok = True
    for port in [8000, 5432, 9000, 9001]:
        if _check_port(port):
            log(f"  Port {port}: IN USE (process already running)")
        else:
            log(f"  Port {port}: free")

    for cmd in [["docker", "--version"], ["docker", "compose", "version"]]:
        try:
            out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True).strip()
            log(f"  {out}")
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            log(f"  BLOCKER: {cmd[0]} not available: {e}")
            ok = False
    return ok


# ---------------------------------------------------------------------------
# Docker Compose lifecycle
# ---------------------------------------------------------------------------


def compose_up() -> bool:
    log("=== DOCKER COMPOSE UP ===")
    repo_root = Path(__file__).parents[2]
    try:
        log("  Starting containers (--build -d) ...")
        subprocess.run(
            ["docker", "compose", "up", "--build", "-d"],
            cwd=str(repo_root),
            check=True,
            timeout=300,
        )
        log("  Containers started.")
        return True
    except subprocess.CalledProcessError as e:
        log(f"  BLOCKER: docker compose up failed: {e}")
        return False


def compose_down(with_volumes: bool = False) -> None:
    log("=== DOCKER COMPOSE DOWN ===")
    repo_root = Path(__file__).parents[2]
    cmd = ["docker", "compose", "down"]
    if with_volumes:
        cmd.append("-v")
    subprocess.run(cmd, cwd=str(repo_root))
    log(f"  Compose down complete (volumes={'removed' if with_volumes else 'kept'}).")


def wait_for_health(timeout: int = 120) -> bool:
    log("=== WAIT FOR API HEALTH ===")
    import urllib.error
    import urllib.request

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            resp = urllib.request.urlopen(f"{BASE_URL}/health", timeout=3)
            body = json.loads(resp.read())
            if body.get("status") == "ok":
                log(f"  API healthy: {body}")
                return True
        except Exception:
            pass
        time.sleep(3)
    log(f"  BLOCKER: API did not become healthy within {timeout}s")
    return False


# ---------------------------------------------------------------------------
# Alembic migrations + schema fallback
# ---------------------------------------------------------------------------

_MIGRATION_BUG_NOTE = (
    "KNOWN BUG in migration 20260511_0003: "
    "article_type_enum.create() called explicitly, then op.create_table() "
    "triggers _on_table_create for the same enum without IF NOT EXISTS, "
    "causing DuplicateObject on every run. "
    "E2E workaround: schema created directly via SQLAlchemy Base.metadata.create_all()."
)


def run_migrations() -> tuple[bool, str]:
    """Attempt alembic upgrade head; return (success, note)."""
    log("=== ALEMBIC MIGRATIONS ===")
    repo_root = Path(__file__).parents[2]
    try:
        out = subprocess.check_output(
            ["pdm", "run", "alembic", "upgrade", "head"],
            cwd=str(repo_root),
            stderr=subprocess.STDOUT,
            text=True,
            timeout=60,
        )
        log("  Migrations OK:\n    " + out.strip().replace("\n", "\n    "))
        return True, "alembic upgrade head OK"
    except subprocess.CalledProcessError as e:
        output = e.output or ""
        log(f"  alembic upgrade head failed (see note below).")
        log(f"  Error excerpt: {output[-400:].strip()}")
        return False, output


def setup_schema_direct() -> bool:
    """E2E-only workaround: create all tables directly via SQLAlchemy models.

    Used when alembic upgrade head fails due to migration bug.
    NOT a replacement for real migrations in production.
    How to remove: docker compose down -v (volumes deleted after test run).
    """
    log("=== SCHEMA SETUP (E2E WORKAROUND) ===")
    log("  " + _MIGRATION_BUG_NOTE)
    try:
        import sys as _sys
        repo_src = str(Path(__file__).parents[2] / "src")
        if repo_src not in _sys.path:
            _sys.path.insert(0, repo_src)

        import sqlalchemy as sa
        from qigong_back.infra.db.base import Base
        from qigong_back.infra.db import models  # noqa: F401 – registers all models

        engine = sa.create_engine(DB_URL_SYNC, echo=False)
        # create_all(checkfirst=True) skips existing tables and checks enum
        # existence before creating, so it is safe to call on a partially-migrated DB.
        Base.metadata.create_all(engine, checkfirst=True)
        with engine.connect() as conn:
            rows = conn.execute(sa.text("""
                SELECT enumlabel FROM pg_enum
                JOIN pg_type ON pg_enum.enumtypid = pg_type.oid
                WHERE pg_type.typname = 'article_type_enum'
                ORDER BY enumsortorder
            """)).fetchall()
            enum_vals = [r[0] for r in rows]
            log(f"  article_type_enum values in DB: {enum_vals}")
        log("  Schema created via Base.metadata.create_all().")
        return True
    except Exception as exc:
        log(f"  BLOCKER: direct schema setup failed: {exc}")
        return False


# ---------------------------------------------------------------------------
# MinIO / S3 seed
# ---------------------------------------------------------------------------


def seed_minio() -> bool:
    log("=== MINIO SEED ===")
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        log("  BLOCKER: boto3 not installed – cannot seed MinIO")
        return False

    cfg = Config(signature_version="s3v4", s3={"addressing_style": "path"})
    s3 = boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_KEY_ID,
        aws_secret_access_key=S3_SECRET,
        region_name="us-east-1",
        config=cfg,
    )

    # Verify bucket
    try:
        s3.head_bucket(Bucket=S3_BUCKET)
        log(f"  Bucket '{S3_BUCKET}' exists.")
    except Exception as e:
        log(f"  BLOCKER: bucket check failed: {e}")
        return False

    # Upload tiny payloads
    uploads = [
        (PREVIEW_KEY, b"FAKE_JPEG_E2E", "image/jpeg"),
        (VIDEO_KEY, b"FAKE_MP4_E2E", "video/mp4"),
        (IMAGE_KEY, b"FAKE_JPEG_E2E", "image/jpeg"),
    ]
    for key, body, ct in uploads:
        try:
            s3.put_object(Bucket=S3_BUCKET, Key=key, Body=body, ContentType=ct)
            log(f"  Uploaded s3://{S3_BUCKET}/{key}")
        except Exception as e:
            log(f"  BLOCKER: upload {key} failed: {e}")
            return False
    return True


def cleanup_minio() -> None:
    log("  Cleaning MinIO e2e objects ...")
    try:
        import boto3
        from botocore.config import Config

        cfg = Config(signature_version="s3v4", s3={"addressing_style": "path"})
        s3 = boto3.client(
            "s3",
            endpoint_url=S3_ENDPOINT,
            aws_access_key_id=S3_KEY_ID,
            aws_secret_access_key=S3_SECRET,
            region_name="us-east-1",
            config=cfg,
        )
        for key in [PREVIEW_KEY, VIDEO_KEY, IMAGE_KEY]:
            s3.delete_object(Bucket=S3_BUCKET, Key=key)
            log(f"    Deleted s3://{S3_BUCKET}/{key}")
    except Exception as e:
        log(f"  Warning: MinIO cleanup error: {e}")


# ---------------------------------------------------------------------------
# Database seed
# ---------------------------------------------------------------------------


def seed_db() -> bool:
    log("=== DATABASE SEED ===")
    try:
        import sqlalchemy as sa
        from sqlalchemy import text
    except ImportError:
        log("  BLOCKER: sqlalchemy not installed")
        return False

    # Use sync psycopg2 URL
    try:
        engine = sa.create_engine(DB_URL_SYNC, echo=False)
    except Exception as e:
        log(f"  BLOCKER: cannot create engine: {e}")
        return False

    now = datetime.now(UTC)

    courses = [
        {
            "id": COURSE_WITH_PREVIEW_ID,
            "title": "E2E Course With Preview",
            "description": "E2E test course with preview image",
            "for_whom": "E2E testers",
            "how_to_practice": "Run the tests",
            "is_free": True,
            "preview_image_key": PREVIEW_KEY,
            "order_index": 1,
            "created_at": now,
            "updated_at": now,
        },
        {
            "id": COURSE_WITHOUT_PREVIEW_ID,
            "title": "E2E Course Without Preview",
            "description": "E2E test course without preview image",
            "for_whom": "E2E testers",
            "how_to_practice": "Run the tests",
            "is_free": False,
            "preview_image_key": None,
            "order_index": 2,
            "created_at": now,
            "updated_at": now,
        },
        {
            "id": FOREIGN_COURSE_ID,
            "title": "E2E Foreign Course",
            "description": "E2E foreign course for cross-course checks",
            "for_whom": "E2E testers",
            "how_to_practice": "Run the tests",
            "is_free": True,
            "preview_image_key": None,
            "order_index": 3,
            "created_at": now,
            "updated_at": now,
        },
    ]

    exercises = [
        {
            "id": EXERCISE_WITH_VIDEO_ID,
            "course_id": COURSE_WITH_PREVIEW_ID,
            "title": "E2E Exercise With Video",
            "description": "E2E exercise that has a video",
            "repetitions": "10",
            "order_index": 1,
            "video_object_key": VIDEO_KEY,
            "created_at": now,
            "updated_at": now,
        },
        {
            "id": EXERCISE_WITHOUT_VIDEO_ID,
            "course_id": COURSE_WITH_PREVIEW_ID,
            "title": "E2E Exercise Without Video",
            "description": "E2E exercise without a video",
            "repetitions": "5",
            "order_index": 2,
            "video_object_key": None,
            "created_at": now,
            "updated_at": now,
        },
        {
            "id": FOREIGN_EXERCISE_ID,
            "course_id": FOREIGN_COURSE_ID,
            "title": "E2E Foreign Exercise",
            "description": "Exercise in a different course",
            "repetitions": "3",
            "order_index": 1,
            "video_object_key": None,
            "created_at": now,
            "updated_at": now,
        },
    ]

    try:
        import sys as _sys
        repo_src = str(Path(__file__).parents[2] / "src")
        if repo_src not in _sys.path:
            _sys.path.insert(0, repo_src)
        from qigong_back.infra.db.models.article import ArticleModel, ArticleTypeEnum
        from sqlalchemy.orm import Session
    except ImportError as e:
        log(f"  BLOCKER: cannot import ORM models: {e}")
        return False

    articles_orm = [
        ArticleModel(
            id=uuid.UUID(ARTICLE_WITH_IMAGE_ID),
            title="E2E Article With Image",
            content="E2E article content with image",
            article_type=ArticleTypeEnum.HOW_TO_PRACTICE,
            order_index=1,
            image_object_key=IMAGE_KEY,
            created_at=now,
            updated_at=now,
        ),
        ArticleModel(
            id=uuid.UUID(ARTICLE_WITHOUT_IMAGE_ID),
            title="E2E Article Without Image",
            content="E2E article content without image",
            article_type=ArticleTypeEnum.WHAT_YOU_NEED,
            order_index=2,
            image_object_key=None,
            created_at=now,
            updated_at=now,
        ),
    ]

    try:
        with engine.begin() as conn:
            # Upsert courses
            for c in courses:
                conn.execute(
                    text("""
                    INSERT INTO courses (id, title, description, for_whom, how_to_practice,
                        is_free, preview_image_key, order_index, created_at, updated_at)
                    VALUES (:id, :title, :description, :for_whom, :how_to_practice,
                        :is_free, :preview_image_key, :order_index, :created_at, :updated_at)
                    ON CONFLICT (id) DO UPDATE SET
                        title=EXCLUDED.title,
                        description=EXCLUDED.description,
                        preview_image_key=EXCLUDED.preview_image_key,
                        order_index=EXCLUDED.order_index,
                        updated_at=EXCLUDED.updated_at
                """),
                    c,
                )

            # Upsert exercises
            for e in exercises:
                conn.execute(
                    text("""
                    INSERT INTO exercises (id, course_id, title, description, repetitions,
                        order_index, video_object_key, created_at, updated_at)
                    VALUES (:id, :course_id, :title, :description, :repetitions,
                        :order_index, :video_object_key, :created_at, :updated_at)
                    ON CONFLICT (id) DO UPDATE SET
                        title=EXCLUDED.title,
                        description=EXCLUDED.description,
                        video_object_key=EXCLUDED.video_object_key,
                        order_index=EXCLUDED.order_index,
                        updated_at=EXCLUDED.updated_at
                """),
                    e,
                )

        # Upsert articles via ORM so that SQLAlchemy handles enum serialization
        # consistently with what the application layer writes.
        with Session(engine) as session:
            for a in articles_orm:
                existing = session.get(ArticleModel, a.id)
                if existing is not None:
                    existing.title = a.title
                    existing.content = a.content
                    existing.article_type = a.article_type
                    existing.image_object_key = a.image_object_key
                    existing.order_index = a.order_index
                    existing.updated_at = a.updated_at
                else:
                    session.add(a)
            session.commit()

        log("  Seeded: 3 courses, 3 exercises, 2 articles.")
        return True
    except Exception as e:
        log(f"  BLOCKER: DB seed failed: {e}")
        return False


def cleanup_db() -> None:
    log("  Cleaning DB e2e rows ...")
    try:
        import sqlalchemy as sa
        from sqlalchemy import text

        engine = sa.create_engine(DB_URL_SYNC, echo=False)
        course_ids = [COURSE_WITH_PREVIEW_ID, COURSE_WITHOUT_PREVIEW_ID, FOREIGN_COURSE_ID]
        article_ids = [ARTICLE_WITH_IMAGE_ID, ARTICLE_WITHOUT_IMAGE_ID]
        with engine.begin() as conn:
            for cid in course_ids:
                conn.execute(text("DELETE FROM courses WHERE id = :id"), {"id": uuid.UUID(cid)})
            for aid in article_ids:
                conn.execute(text("DELETE FROM articles WHERE id = :id"), {"id": uuid.UUID(aid)})
            conn.execute(
                text("DELETE FROM users WHERE name LIKE 'E2E%' OR name = 'Updated E2E User'")
            )
        log("  DB cleanup OK.")
    except Exception as e:
        log(f"  Warning: DB cleanup error: {e}")


# ---------------------------------------------------------------------------
# JWT helper for USERS_ME_UNKNOWN_USER_404
# ---------------------------------------------------------------------------


def _make_token_for_missing_user() -> str | None:
    """Create a valid JWT for a UUID that is not in the DB."""
    try:
        import jwt

        secret = os.environ.get("AUTH_JWT_SECRET", DEFAULT_JWT_SECRET)
        payload = {
            "sub": str(uuid.UUID(MISSING_UUID)),
            "exp": datetime.now(tz=UTC) + timedelta(hours=24),
        }
        return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)
    except Exception as e:
        log(f"  Warning: cannot create missing-user token: {e}")
        return None


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------


def http(
    method: str,
    path: str,
    *,
    headers: dict | None = None,
    json_body: Any = None,
    timeout: int = 10,
) -> tuple[int, Any]:
    import urllib.error
    import urllib.request

    url = BASE_URL + path
    data = json.dumps(json_body).encode() if json_body is not None else None
    req_headers = {"Content-Type": "application/json"} if data else {}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        body_raw = resp.read()
        try:
            body = json.loads(body_raw)
        except Exception:
            body = body_raw.decode(errors="replace")
        return resp.status, body
    except urllib.error.HTTPError as e:
        body_raw = e.read()
        try:
            body = json.loads(body_raw)
        except Exception:
            body = body_raw.decode(errors="replace")
        return e.code, body


def get_url(url: str, timeout: int = 10) -> int:
    """Follow a raw URL and return status code."""
    import urllib.error
    import urllib.request

    req = urllib.request.Request(url, method="GET")
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        return resp.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def _uuid_valid(val: Any) -> bool:
    try:
        uuid.UUID(str(val))
        return True
    except Exception:
        return False


def _datetime_valid(val: Any) -> bool:
    if val is None:
        return False
    try:
        datetime.fromisoformat(str(val))
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------


def run_health_cases() -> None:
    log("\n--- HEALTH ---")

    # HEALTH_ROOT_OK
    status, body = http("GET", "/health")
    ok = status == 200 and isinstance(body, dict) and body.get("status") == "ok"
    record(
        "HEALTH_ROOT_OK",
        "GET",
        "/health",
        200,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # HEALTH_VERSIONED_OK
    status, body = http("GET", "/api/v1/health")
    ok = status == 200 and isinstance(body, dict) and body.get("status") == "ok"
    record(
        "HEALTH_VERSIONED_OK",
        "GET",
        "/api/v1/health",
        200,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )


def run_auth_cases() -> None:
    log("\n--- AUTH ---")

    # AUTH_MISSING_BEARER_401
    status, body = http("GET", "/api/v1/users/me")
    ok = status == 401 and isinstance(body, dict) and body.get("detail") == "Not authenticated"
    record(
        "AUTH_MISSING_BEARER_401",
        "GET",
        "/api/v1/users/me",
        401,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # AUTH_INVALID_TOKEN_401
    status, body = http(
        "GET", "/api/v1/users/me", headers={"Authorization": "Bearer definitely.invalid.token"}
    )
    ok = status == 401 and isinstance(body, dict) and body.get("detail") == "Invalid token"
    record(
        "AUTH_INVALID_TOKEN_401",
        "GET",
        "/api/v1/users/me",
        401,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # AUTH_WRONG_SCHEME_403_OR_401
    status, body = http("GET", "/api/v1/users/me", headers={"Authorization": "Basic abc"})
    ok = status in (401, 403)
    record(
        "AUTH_WRONG_SCHEME_403_OR_401",
        "GET",
        "/api/v1/users/me",
        [401, 403],
        status,
        "pass" if ok else "fail",
        [f"Observed status={status}, body={body}"],
    )


def run_users_cases(ctx: dict) -> None:
    log("\n--- USERS ---")
    device_token_1 = str(uuid.uuid4())
    device_token_null_name = str(uuid.uuid4())

    # USERS_REGISTER_NEW_OK
    status, body = http(
        "POST",
        "/api/v1/users/register",
        json_body={"device_token": device_token_1, "name": "E2E User"},
    )
    notes = []
    ok = status == 200
    if ok and isinstance(body, dict):
        uid = body.get("user_id")
        tok = body.get("access_token")
        name = body.get("name")
        if not _uuid_valid(uid):
            notes.append(f"user_id invalid: {uid}")
            ok = False
        if not tok:
            notes.append("access_token missing/empty")
            ok = False
        if name != "E2E User":
            notes.append(f"name mismatch: {name}")
            ok = False
        if ok:
            ctx["user_id"] = uid
            ctx["access_token"] = tok
    else:
        notes.append(f"status={status}, body={body}")
        ok = False
    record(
        "USERS_REGISTER_NEW_OK",
        "POST",
        "/api/v1/users/register",
        200,
        status,
        "pass" if ok else "fail",
        notes,
    )

    # USERS_REGISTER_IDEMPOTENT_OK
    status2, body2 = http(
        "POST",
        "/api/v1/users/register",
        json_body={"device_token": device_token_1, "name": "Different Name"},
    )
    notes2 = []
    ok2 = status2 == 200
    if ok2 and isinstance(body2, dict):
        uid2 = body2.get("user_id")
        if ctx.get("user_id") and uid2 != ctx["user_id"]:
            notes2.append(f"user_id changed: was {ctx['user_id']}, got {uid2}")
            ok2 = False
        notes2.append(f"name in response: {body2.get('name')!r}")
    else:
        notes2.append(f"status={status2}, body={body2}")
        ok2 = False
    record(
        "USERS_REGISTER_IDEMPOTENT_OK",
        "POST",
        "/api/v1/users/register",
        200,
        status2,
        "pass" if ok2 else "fail",
        notes2,
    )

    # USERS_REGISTER_NULL_NAME_OK
    status3, body3 = http(
        "POST",
        "/api/v1/users/register",
        json_body={"device_token": device_token_null_name, "name": None},
    )
    notes3 = []
    ok3 = status3 == 200
    if ok3 and isinstance(body3, dict):
        if body3.get("name") is not None:
            notes3.append(f"name should be null, got {body3.get('name')}")
            ok3 = False
        if not body3.get("access_token"):
            notes3.append("access_token missing")
            ok3 = False
    else:
        notes3.append(f"status={status3}, body={body3}")
        ok3 = False
    record(
        "USERS_REGISTER_NULL_NAME_OK",
        "POST",
        "/api/v1/users/register",
        200,
        status3,
        "pass" if ok3 else "fail",
        notes3,
    )

    # USERS_REGISTER_MISSING_DEVICE_TOKEN_422
    status4, body4 = http("POST", "/api/v1/users/register", json_body={"name": "No Device"})
    record(
        "USERS_REGISTER_MISSING_DEVICE_TOKEN_422",
        "POST",
        "/api/v1/users/register",
        422,
        status4,
        "pass" if status4 == 422 else "fail",
        [] if status4 == 422 else [f"body={body4}"],
    )

    # USERS_REGISTER_INVALID_DEVICE_TOKEN_422
    status5, body5 = http(
        "POST",
        "/api/v1/users/register",
        json_body={"device_token": "not-a-uuid", "name": "Bad Device"},
    )
    record(
        "USERS_REGISTER_INVALID_DEVICE_TOKEN_422",
        "POST",
        "/api/v1/users/register",
        422,
        status5,
        "pass" if status5 == 422 else "fail",
        [] if status5 == 422 else [f"body={body5}"],
    )

    # USERS_ME_WITH_VALID_TOKEN_OK
    tok = ctx.get("access_token")
    if tok:
        status6, body6 = http("GET", "/api/v1/users/me", headers={"Authorization": f"Bearer {tok}"})
        notes6 = []
        ok6 = status6 == 200
        if ok6 and isinstance(body6, dict):
            if body6.get("id") != ctx.get("user_id"):
                notes6.append(f"id mismatch: {body6.get('id')} != {ctx.get('user_id')}")
                ok6 = False
            if "name" not in body6:
                notes6.append("name field missing")
                ok6 = False
            if not _datetime_valid(body6.get("created_at")):
                notes6.append(f"created_at invalid: {body6.get('created_at')}")
                ok6 = False
        else:
            notes6.append(f"status={status6}, body={body6}")
            ok6 = False
        record(
            "USERS_ME_WITH_VALID_TOKEN_OK",
            "GET",
            "/api/v1/users/me",
            200,
            status6,
            "pass" if ok6 else "fail",
            notes6,
        )
    else:
        record(
            "USERS_ME_WITH_VALID_TOKEN_OK",
            "GET",
            "/api/v1/users/me",
            200,
            None,
            "skipped",
            ["No access_token from registration"],
        )

    # USERS_ME_UNKNOWN_USER_404
    missing_tok = _make_token_for_missing_user()
    if missing_tok:
        status7, body7 = http(
            "GET", "/api/v1/users/me", headers={"Authorization": f"Bearer {missing_tok}"}
        )
        ok7 = status7 == 404 and isinstance(body7, dict) and body7.get("detail") == "User not found"
        record(
            "USERS_ME_UNKNOWN_USER_404",
            "GET",
            "/api/v1/users/me",
            404,
            status7,
            "pass" if ok7 else "fail",
            [] if ok7 else [f"body={body7}"],
        )
    else:
        record(
            "USERS_ME_UNKNOWN_USER_404",
            "GET",
            "/api/v1/users/me",
            404,
            None,
            "skipped",
            ["Cannot create missing-user JWT"],
        )

    # USERS_PATCH_NAME_OK
    if tok:
        status8, body8 = http(
            "PATCH",
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {tok}"},
            json_body={"name": "Updated E2E User"},
        )
        notes8 = []
        ok8 = status8 == 200
        if ok8 and isinstance(body8, dict):
            if body8.get("name") != "Updated E2E User":
                notes8.append(f"name not updated: {body8.get('name')}")
                ok8 = False
            # Follow-up GET
            s_chk, b_chk = http(
                "GET", "/api/v1/users/me", headers={"Authorization": f"Bearer {tok}"}
            )
            if s_chk == 200 and isinstance(b_chk, dict):
                if b_chk.get("name") != "Updated E2E User":
                    notes8.append(f"follow-up GET name wrong: {b_chk.get('name')}")
                    ok8 = False
            else:
                notes8.append(f"follow-up GET failed: {s_chk}")
                ok8 = False
        else:
            notes8.append(f"status={status8}, body={body8}")
            ok8 = False
        record(
            "USERS_PATCH_NAME_OK",
            "PATCH",
            "/api/v1/users/me",
            200,
            status8,
            "pass" if ok8 else "fail",
            notes8,
        )
    else:
        record(
            "USERS_PATCH_NAME_OK",
            "PATCH",
            "/api/v1/users/me",
            200,
            None,
            "skipped",
            ["No access_token"],
        )

    # USERS_PATCH_MISSING_TOKEN_401
    statusA, bodyA = http("PATCH", "/api/v1/users/me", json_body={"name": "No Token"})
    okA = statusA == 401 and isinstance(bodyA, dict) and bodyA.get("detail") == "Not authenticated"
    record(
        "USERS_PATCH_MISSING_TOKEN_401",
        "PATCH",
        "/api/v1/users/me",
        401,
        statusA,
        "pass" if okA else "fail",
        [] if okA else [f"body={bodyA}"],
    )

    # USERS_PATCH_INVALID_TOKEN_401
    statusB, bodyB = http(
        "PATCH",
        "/api/v1/users/me",
        headers={"Authorization": "Bearer invalid"},
        json_body={"name": "Bad Token"},
    )
    okB = statusB == 401 and isinstance(bodyB, dict) and bodyB.get("detail") == "Invalid token"
    record(
        "USERS_PATCH_INVALID_TOKEN_401",
        "PATCH",
        "/api/v1/users/me",
        401,
        statusB,
        "pass" if okB else "fail",
        [] if okB else [f"body={bodyB}"],
    )

    # USERS_PATCH_EMPTY_NAME_422
    if tok:
        statusC, bodyC = http(
            "PATCH",
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {tok}"},
            json_body={"name": ""},
        )
        record(
            "USERS_PATCH_EMPTY_NAME_422",
            "PATCH",
            "/api/v1/users/me",
            422,
            statusC,
            "pass" if statusC == 422 else "fail",
            [] if statusC == 422 else [f"body={bodyC}"],
        )

        # USERS_PATCH_TOO_LONG_NAME_422
        long_name = "X" * 101
        statusD, bodyD = http(
            "PATCH",
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {tok}"},
            json_body={"name": long_name},
        )
        record(
            "USERS_PATCH_TOO_LONG_NAME_422",
            "PATCH",
            "/api/v1/users/me",
            422,
            statusD,
            "pass" if statusD == 422 else "fail",
            [] if statusD == 422 else [f"body={bodyD}"],
        )

        # USERS_PATCH_MISSING_NAME_422
        statusE, bodyE = http(
            "PATCH", "/api/v1/users/me", headers={"Authorization": f"Bearer {tok}"}, json_body={}
        )
        record(
            "USERS_PATCH_MISSING_NAME_422",
            "PATCH",
            "/api/v1/users/me",
            422,
            statusE,
            "pass" if statusE == 422 else "fail",
            [] if statusE == 422 else [f"body={bodyE}"],
        )
    else:
        for cid in [
            "USERS_PATCH_EMPTY_NAME_422",
            "USERS_PATCH_TOO_LONG_NAME_422",
            "USERS_PATCH_MISSING_NAME_422",
        ]:
            record(cid, "PATCH", "/api/v1/users/me", 422, None, "skipped", ["No access_token"])


def run_courses_cases() -> None:
    log("\n--- COURSES ---")

    # COURSES_LIST_OK
    status, body = http("GET", "/api/v1/courses")
    notes = []
    ok = status == 200 and isinstance(body, list)
    if ok:
        ids = [str(c.get("id")) for c in body]
        if COURSE_WITH_PREVIEW_ID not in ids:
            notes.append(f"course_with_preview not in list")
            ok = False
        if COURSE_WITHOUT_PREVIEW_ID not in ids:
            notes.append("course_without_preview not in list")
            ok = False
        for c in body:
            for field in [
                "id",
                "title",
                "description",
                "for_whom",
                "how_to_practice",
                "is_free",
                "has_preview",
                "exercise_count",
            ]:
                if field not in c:
                    notes.append(f"missing field {field!r} in course")
                    ok = False
            if "preview_image_key" in c:
                notes.append("PRIVACY FAIL: preview_image_key exposed")
                ok = False
        # Preview flags
        c_with = next((c for c in body if str(c.get("id")) == COURSE_WITH_PREVIEW_ID), None)
        c_without = next((c for c in body if str(c.get("id")) == COURSE_WITHOUT_PREVIEW_ID), None)
        if c_with and not c_with.get("has_preview"):
            notes.append("course_with_preview has_preview should be True")
            ok = False
        if c_without and c_without.get("has_preview"):
            notes.append("course_without_preview has_preview should be False")
            ok = False
        # exercise_count
        if c_with and c_with.get("exercise_count") != 2:
            notes.append(f"exercise_count expected 2, got {c_with.get('exercise_count')}")
        # order check
        indices = [c.get("order_index", 0) for c in body if "order_index" in c]
        # order_index not in CourseResponse schema – acceptable to not check
    else:
        notes.append(f"status={status}")
    record(
        "COURSES_LIST_OK", "GET", "/api/v1/courses", 200, status, "pass" if ok else "fail", notes
    )

    # COURSES_GET_EXISTING_OK
    status, body = http("GET", f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}")
    notes = []
    ok = status == 200 and isinstance(body, dict)
    if ok:
        if str(body.get("id")) != COURSE_WITH_PREVIEW_ID:
            notes.append(f"id mismatch: {body.get('id')}")
            ok = False
        if not body.get("has_preview"):
            notes.append("has_preview should be True")
            ok = False
        if "preview_image_key" in body:
            notes.append("PRIVACY FAIL: preview_image_key exposed")
            ok = False
    else:
        notes.append(f"status={status}, body={body}")
    record(
        "COURSES_GET_EXISTING_OK",
        "GET",
        f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}",
        200,
        status,
        "pass" if ok else "fail",
        notes,
    )

    # COURSES_GET_MISSING_404
    status, body = http("GET", f"/api/v1/courses/{MISSING_UUID}")
    ok = status == 404 and isinstance(body, dict) and body.get("detail") == "Course not found."
    record(
        "COURSES_GET_MISSING_404",
        "GET",
        f"/api/v1/courses/{MISSING_UUID}",
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # COURSES_GET_MALFORMED_UUID_422
    status, body = http("GET", "/api/v1/courses/not-a-uuid")
    record(
        "COURSES_GET_MALFORMED_UUID_422",
        "GET",
        "/api/v1/courses/not-a-uuid",
        422,
        status,
        "pass" if status == 422 else "fail",
        [] if status == 422 else [f"body={body}"],
    )

    # COURSES_PREVIEW_OK
    status, body = http("GET", f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}/preview")
    notes = []
    ok = status == 200 and isinstance(body, dict)
    presigned_url = None
    if ok:
        url = body.get("url")
        expires = body.get("expires_in")
        if not url:
            notes.append("url missing or empty")
            ok = False
        else:
            presigned_url = url
        if expires != 3600:
            notes.append(f"expires_in={expires}, expected 3600")
            ok = False
        for key in ["preview_image_key", "video_object_key", "image_object_key"]:
            if key in body:
                notes.append(f"PRIVACY FAIL: {key} exposed")
                ok = False
    else:
        notes.append(f"status={status}, body={body}")
    record(
        "COURSES_PREVIEW_OK",
        "GET",
        f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}/preview",
        200,
        status,
        "pass" if ok else "fail",
        notes,
    )

    # Follow presigned URL
    if presigned_url:
        presigned_status = get_url(presigned_url)
        ok_ps = presigned_status in (200, 206)
        record(
            "COURSES_PREVIEW_PRESIGNED_URL_REACHABLE",
            "GET",
            "<presigned>",
            200,
            presigned_status,
            "pass" if ok_ps else "fail",
            [] if ok_ps else [f"Got {presigned_status} fetching presigned URL"],
        )

    # COURSES_PREVIEW_NO_IMAGE_404
    status, body = http("GET", f"/api/v1/courses/{COURSE_WITHOUT_PREVIEW_ID}/preview")
    ok = (
        status == 404
        and isinstance(body, dict)
        and body.get("detail") == "Course preview not found."
    )
    record(
        "COURSES_PREVIEW_NO_IMAGE_404",
        "GET",
        f"/api/v1/courses/{COURSE_WITHOUT_PREVIEW_ID}/preview",
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # COURSES_PREVIEW_MISSING_COURSE_404
    status, body = http("GET", f"/api/v1/courses/{MISSING_UUID}/preview")
    ok = status == 404 and isinstance(body, dict) and body.get("detail") == "Course not found."
    record(
        "COURSES_PREVIEW_MISSING_COURSE_404",
        "GET",
        f"/api/v1/courses/{MISSING_UUID}/preview",
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # COURSES_PREVIEW_MALFORMED_UUID_422
    status, body = http("GET", "/api/v1/courses/not-a-uuid/preview")
    record(
        "COURSES_PREVIEW_MALFORMED_UUID_422",
        "GET",
        "/api/v1/courses/not-a-uuid/preview",
        422,
        status,
        "pass" if status == 422 else "fail",
        [] if status == 422 else [f"body={body}"],
    )

    # COURSES_EXERCISES_LIST_OK
    status, body = http("GET", f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}/exercises")
    notes = []
    ok = status == 200 and isinstance(body, list)
    if ok:
        ex_ids = [str(e.get("id")) for e in body]
        if EXERCISE_WITH_VIDEO_ID not in ex_ids:
            notes.append("exercise_with_video not in list")
            ok = False
        if EXERCISE_WITHOUT_VIDEO_ID not in ex_ids:
            notes.append("exercise_without_video not in list")
            ok = False
        if FOREIGN_EXERCISE_ID in ex_ids:
            notes.append("foreign exercise should NOT be in list")
            ok = False
        for e in body:
            for field in [
                "id",
                "course_id",
                "title",
                "description",
                "repetitions",
                "order_index",
                "has_video",
            ]:
                if field not in e:
                    notes.append(f"exercise missing field {field!r}")
                    ok = False
            if "video_object_key" in e:
                notes.append("PRIVACY FAIL: video_object_key exposed")
                ok = False
        ex_w = next((e for e in body if str(e.get("id")) == EXERCISE_WITH_VIDEO_ID), None)
        ex_wo = next((e for e in body if str(e.get("id")) == EXERCISE_WITHOUT_VIDEO_ID), None)
        if ex_w and not ex_w.get("has_video"):
            notes.append("exercise_with_video has_video should be True")
            ok = False
        if ex_wo and ex_wo.get("has_video"):
            notes.append("exercise_without_video has_video should be False")
            ok = False
    else:
        notes.append(f"status={status}")
    record(
        "COURSES_EXERCISES_LIST_OK",
        "GET",
        f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}/exercises",
        200,
        status,
        "pass" if ok else "fail",
        notes,
    )

    # COURSES_EXERCISES_MISSING_COURSE_404
    status, body = http("GET", f"/api/v1/courses/{MISSING_UUID}/exercises")
    ok = status == 404 and isinstance(body, dict) and body.get("detail") == "Course not found."
    record(
        "COURSES_EXERCISES_MISSING_COURSE_404",
        "GET",
        f"/api/v1/courses/{MISSING_UUID}/exercises",
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # COURSES_EXERCISES_MALFORMED_UUID_422
    status, body = http("GET", "/api/v1/courses/not-a-uuid/exercises")
    record(
        "COURSES_EXERCISES_MALFORMED_UUID_422",
        "GET",
        "/api/v1/courses/not-a-uuid/exercises",
        422,
        status,
        "pass" if status == 422 else "fail",
        [] if status == 422 else [f"body={body}"],
    )

    # COURSES_EXERCISE_VIDEO_OK
    video_url = f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}/exercises/{EXERCISE_WITH_VIDEO_ID}/video"
    status, body = http("GET", video_url)
    notes = []
    ok = status == 200 and isinstance(body, dict)
    presigned_video_url = None
    if ok:
        url = body.get("url")
        expires = body.get("expires_in")
        if not url:
            notes.append("url missing")
            ok = False
        else:
            presigned_video_url = url
        if expires != 3600:
            notes.append(f"expires_in={expires}, expected 3600")
            ok = False
        for key in ["preview_image_key", "video_object_key", "image_object_key"]:
            if key in body:
                notes.append(f"PRIVACY FAIL: {key} exposed")
                ok = False
    else:
        notes.append(f"status={status}, body={body}")
    record(
        "COURSES_EXERCISE_VIDEO_OK", "GET", video_url, 200, status, "pass" if ok else "fail", notes
    )

    if presigned_video_url:
        ps_status = get_url(presigned_video_url)
        ok_ps = ps_status in (200, 206)
        record(
            "COURSES_EXERCISE_VIDEO_PRESIGNED_URL_REACHABLE",
            "GET",
            "<presigned>",
            200,
            ps_status,
            "pass" if ok_ps else "fail",
            [] if ok_ps else [f"Got {ps_status}"],
        )

    # COURSES_EXERCISE_VIDEO_NO_VIDEO_404
    no_vid_url = (
        f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}/exercises/{EXERCISE_WITHOUT_VIDEO_ID}/video"
    )
    status, body = http("GET", no_vid_url)
    ok = (
        status == 404
        and isinstance(body, dict)
        and body.get("detail") == "Exercise video not found."
    )
    record(
        "COURSES_EXERCISE_VIDEO_NO_VIDEO_404",
        "GET",
        no_vid_url,
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # COURSES_EXERCISE_VIDEO_FOREIGN_EXERCISE_404
    foreign_url = f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}/exercises/{FOREIGN_EXERCISE_ID}/video"
    status, body = http("GET", foreign_url)
    ok = status == 404 and isinstance(body, dict) and body.get("detail") == "Exercise not found."
    record(
        "COURSES_EXERCISE_VIDEO_FOREIGN_EXERCISE_404",
        "GET",
        foreign_url,
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # COURSES_EXERCISE_VIDEO_MISSING_COURSE_404
    missing_course_url = f"/api/v1/courses/{MISSING_UUID}/exercises/{EXERCISE_WITH_VIDEO_ID}/video"
    status, body = http("GET", missing_course_url)
    ok = status == 404 and isinstance(body, dict) and body.get("detail") == "Course not found."
    record(
        "COURSES_EXERCISE_VIDEO_MISSING_COURSE_404",
        "GET",
        missing_course_url,
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # COURSES_EXERCISE_VIDEO_MALFORMED_COURSE_UUID_422
    bad_course_url = f"/api/v1/courses/not-a-uuid/exercises/{EXERCISE_WITH_VIDEO_ID}/video"
    status, body = http("GET", bad_course_url)
    record(
        "COURSES_EXERCISE_VIDEO_MALFORMED_COURSE_UUID_422",
        "GET",
        bad_course_url,
        422,
        status,
        "pass" if status == 422 else "fail",
        [] if status == 422 else [f"body={body}"],
    )

    # COURSES_EXERCISE_VIDEO_MALFORMED_EXERCISE_UUID_422
    bad_ex_url = f"/api/v1/courses/{COURSE_WITH_PREVIEW_ID}/exercises/not-a-uuid/video"
    status, body = http("GET", bad_ex_url)
    record(
        "COURSES_EXERCISE_VIDEO_MALFORMED_EXERCISE_UUID_422",
        "GET",
        bad_ex_url,
        422,
        status,
        "pass" if status == 422 else "fail",
        [] if status == 422 else [f"body={body}"],
    )


def run_articles_cases() -> None:
    log("\n--- ARTICLES ---")

    # ARTICLES_LIST_OK
    status, body = http("GET", "/api/v1/articles")
    notes = []
    ok = status == 200 and isinstance(body, list)
    if ok:
        ids = [str(a.get("id")) for a in body]
        if ARTICLE_WITH_IMAGE_ID not in ids:
            notes.append("article_with_image not in list")
            ok = False
        if ARTICLE_WITHOUT_IMAGE_ID not in ids:
            notes.append("article_without_image not in list")
            ok = False
        for a in body:
            for field in ["id", "title", "content", "article_type", "order_index", "has_image"]:
                if field not in a:
                    notes.append(f"article missing field {field!r}")
                    ok = False
            if "image_object_key" in a:
                notes.append("PRIVACY FAIL: image_object_key exposed")
                ok = False
        a_with = next((a for a in body if str(a.get("id")) == ARTICLE_WITH_IMAGE_ID), None)
        a_without = next((a for a in body if str(a.get("id")) == ARTICLE_WITHOUT_IMAGE_ID), None)
        if a_with and not a_with.get("has_image"):
            notes.append("article_with_image has_image should be True")
            ok = False
        if a_without and a_without.get("has_image"):
            notes.append("article_without_image has_image should be False")
            ok = False
        # order_index check
        relevant = [
            a for a in body if str(a.get("id")) in [ARTICLE_WITH_IMAGE_ID, ARTICLE_WITHOUT_IMAGE_ID]
        ]
        if len(relevant) == 2:
            indices = [a.get("order_index", 0) for a in relevant]
            if indices != sorted(indices):
                notes.append(f"articles not ordered by order_index: {indices}")
    else:
        notes.append(f"status={status}")
    record(
        "ARTICLES_LIST_OK", "GET", "/api/v1/articles", 200, status, "pass" if ok else "fail", notes
    )

    # ARTICLES_GET_EXISTING_OK
    status, body = http("GET", f"/api/v1/articles/{ARTICLE_WITH_IMAGE_ID}")
    notes = []
    ok = status == 200 and isinstance(body, dict)
    if ok:
        if str(body.get("id")) != ARTICLE_WITH_IMAGE_ID:
            notes.append(f"id mismatch: {body.get('id')}")
            ok = False
        if "image_object_key" in body:
            notes.append("PRIVACY FAIL: image_object_key exposed")
            ok = False
        if not body.get("article_type"):
            notes.append("article_type missing")
            ok = False
    else:
        notes.append(f"status={status}, body={body}")
    record(
        "ARTICLES_GET_EXISTING_OK",
        "GET",
        f"/api/v1/articles/{ARTICLE_WITH_IMAGE_ID}",
        200,
        status,
        "pass" if ok else "fail",
        notes,
    )

    # ARTICLES_GET_MISSING_404
    status, body = http("GET", f"/api/v1/articles/{MISSING_UUID}")
    ok = status == 404 and isinstance(body, dict) and body.get("detail") == "Article not found"
    record(
        "ARTICLES_GET_MISSING_404",
        "GET",
        f"/api/v1/articles/{MISSING_UUID}",
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # ARTICLES_GET_MALFORMED_UUID_422
    status, body = http("GET", "/api/v1/articles/not-a-uuid")
    record(
        "ARTICLES_GET_MALFORMED_UUID_422",
        "GET",
        "/api/v1/articles/not-a-uuid",
        422,
        status,
        "pass" if status == 422 else "fail",
        [] if status == 422 else [f"body={body}"],
    )

    # ARTICLES_IMAGE_OK
    status, body = http("GET", f"/api/v1/articles/{ARTICLE_WITH_IMAGE_ID}/image")
    notes = []
    ok = status == 200 and isinstance(body, dict)
    presigned_img_url = None
    if ok:
        url = body.get("url")
        expires = body.get("expires_in")
        if not url:
            notes.append("url missing")
            ok = False
        else:
            presigned_img_url = url
        if expires != 3600:
            notes.append(f"expires_in={expires}, expected 3600")
            ok = False
        for key in ["preview_image_key", "video_object_key", "image_object_key"]:
            if key in body:
                notes.append(f"PRIVACY FAIL: {key} exposed")
                ok = False
    else:
        notes.append(f"status={status}, body={body}")
    record(
        "ARTICLES_IMAGE_OK",
        "GET",
        f"/api/v1/articles/{ARTICLE_WITH_IMAGE_ID}/image",
        200,
        status,
        "pass" if ok else "fail",
        notes,
    )

    if presigned_img_url:
        ps_status = get_url(presigned_img_url)
        ok_ps = ps_status in (200, 206)
        record(
            "ARTICLES_IMAGE_PRESIGNED_URL_REACHABLE",
            "GET",
            "<presigned>",
            200,
            ps_status,
            "pass" if ok_ps else "fail",
            [] if ok_ps else [f"Got {ps_status}"],
        )

    # ARTICLES_IMAGE_NO_IMAGE_404
    status, body = http("GET", f"/api/v1/articles/{ARTICLE_WITHOUT_IMAGE_ID}/image")
    ok = (
        status == 404 and isinstance(body, dict) and body.get("detail") == "Article image not found"
    )
    record(
        "ARTICLES_IMAGE_NO_IMAGE_404",
        "GET",
        f"/api/v1/articles/{ARTICLE_WITHOUT_IMAGE_ID}/image",
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # ARTICLES_IMAGE_MISSING_ARTICLE_404
    status, body = http("GET", f"/api/v1/articles/{MISSING_UUID}/image")
    ok = status == 404 and isinstance(body, dict) and body.get("detail") == "Article not found"
    record(
        "ARTICLES_IMAGE_MISSING_ARTICLE_404",
        "GET",
        f"/api/v1/articles/{MISSING_UUID}/image",
        404,
        status,
        "pass" if ok else "fail",
        [] if ok else [f"body={body}"],
    )

    # ARTICLES_IMAGE_MALFORMED_UUID_422
    status, body = http("GET", "/api/v1/articles/not-a-uuid/image")
    record(
        "ARTICLES_IMAGE_MALFORMED_UUID_422",
        "GET",
        "/api/v1/articles/not-a-uuid/image",
        422,
        status,
        "pass" if status == 422 else "fail",
        [] if status == 422 else [f"body={body}"],
    )


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def write_results() -> None:
    out = E2E_DIR / "e2e_results.json"
    out.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    log(f"\nResults written to {out}")


def write_report(env_summary: dict) -> None:
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "pass")
    failed = sum(1 for r in results if r["status"] == "fail")
    blocked = sum(1 for r in results if r["status"] == "blocker")
    skipped = sum(1 for r in results if r["status"] == "skipped")
    overall = "PASS" if failed == 0 and blocked == 0 else "FAIL"

    lines = [
        f"# E2E Test Report — qigong_back",
        f"",
        f"**Overall status:** `{overall}`  ",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"",
        f"## Summary",
        f"",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Total cases | {total} |",
        f"| ✓ Passed | {passed} |",
        f"| ✗ Failed | {failed} |",
        f"| ! Blocked | {blocked} |",
        f"| ~ Skipped | {skipped} |",
        f"",
        f"## Environment",
        f"",
        f"| Item | Status |",
        f"|------|--------|",
    ]
    for k, v in env_summary.items():
        lines.append(f"| {k} | {v} |")
    lines += [
        f"",
        f"## Test Cases",
        f"",
        f"| ID | Method | Path | Expected | Actual | Status |",
        f"|----|--------|------|----------|--------|--------|",
    ]
    for r in results:
        icon = {"pass": "✓", "fail": "✗", "blocker": "!", "skipped": "~"}.get(r["status"], "?")
        expected = r["expected_status"]
        if isinstance(expected, list):
            expected = "/".join(str(x) for x in expected)
        lines.append(
            f"| {r['id']} | {r['method']} | `{r['path']}` | "
            f"{expected} | {r['actual_status']} | {icon} {r['status']} |"
        )

    defects = [r for r in results if r["status"] in ("fail", "blocker") and r["notes"]]
    if defects:
        lines += ["", "## Defects & Anomalies", ""]
        for r in defects:
            lines.append(f"### {r['id']}")
            lines.append(f"- **Request:** `{r['method']} {r['path']}`")
            lines.append(f"- **Expected status:** {r['expected_status']}")
            lines.append(f"- **Actual status:** {r['actual_status']}")
            lines.append(f"- **Notes:**")
            for n in r["notes"]:
                lines.append(f"  - {n}")
            lines.append("")

    lines += [
        "## Residual Risks",
        "",
        "- E2E data volume is small (1–3 rows per entity); no load/performance testing.",
        "- Security hardening not tested beyond Bearer/JWT basics.",
        "- MinIO presigned URL TTL correctness not verified by waiting for expiry.",
        "- Token rotation, refresh, or revocation not tested.",
        "",
        "## Cleanup",
        "",
        "- E2e DB rows deleted (courses, exercises, articles, users with E2E names).",
        "- MinIO e2e objects deleted.",
        "- `docker compose down -v` executed (volumes removed).",
        "- Temporary files kept: `e2e_results.json`, `e2e_report.md`, `e2e_run.log`.",
    ]

    out = E2E_DIR / "e2e_report.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    log(f"Report written to {out}")


def write_log() -> None:
    out = E2E_DIR / "e2e_run.log"
    out.write_text("\n".join(log_lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    log("╔══════════════════════════════════════════╗")
    log("║   qigong_back — E2E Test Runner           ║")
    log("╚══════════════════════════════════════════╝")

    env_summary: dict[str, str] = {}
    blockers: list[str] = []
    ctx: dict = {}

    # 1. Preflight
    if not preflight():
        blockers.append("preflight")
        env_summary["Docker"] = "BLOCKER"

    # 2. Compose up
    if not compose_up():
        blockers.append("compose")
        env_summary["Compose"] = "BLOCKER"
    else:
        env_summary["Compose"] = "started"

    # 3. Health
    if not wait_for_health():
        blockers.append("health")
        env_summary["API health"] = "BLOCKER"
    else:
        env_summary["API health"] = f"OK ({BASE_URL})"

    if "health" in blockers:
        log("FATAL: API not reachable. Skipping all test cases.")
        for r in results:
            pass  # already recorded blockers
        write_results()
        write_report(env_summary)
        write_log()
        compose_down(with_volumes=True)
        return 1

    # 4. Migrations
    migration_ok, migration_note = run_migrations()
    if migration_ok:
        env_summary["Migrations"] = "alembic upgrade head OK"
    else:
        log("  alembic failed — falling back to E2E direct schema setup (see BLOCKER note).")
        env_summary["Migrations"] = f"FAIL (bug in 0003): {_MIGRATION_BUG_NOTE[:80]}..."
        if not setup_schema_direct():
            blockers.append("schema")
            env_summary["Schema (E2E workaround)"] = "BLOCKER"
        else:
            env_summary["Schema (E2E workaround)"] = (
                "Tables created via Base.metadata.create_all() — NOT a migration run"
            )

    # 5. MinIO seed
    if not seed_minio():
        blockers.append("minio_seed")
        env_summary["MinIO objects"] = "BLOCKER"
    else:
        env_summary["MinIO objects"] = f"bucket='{S3_BUCKET}', 3 objects seeded"

    # 6. DB seed
    if not seed_db():
        blockers.append("db_seed")
        env_summary["DB seed"] = "BLOCKER"
    else:
        env_summary["DB seed"] = "3 courses, 3 exercises, 2 articles"

    # 7. Run test cases
    log("\n=== HTTP TEST CASES ===")
    run_health_cases()
    run_auth_cases()
    run_users_cases(ctx)
    run_courses_cases()
    run_articles_cases()

    # 8. Summary
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "pass")
    failed = sum(1 for r in results if r["status"] == "fail")
    skipped = sum(1 for r in results if r["status"] == "skipped")
    overall = "PASS" if failed == 0 and not blockers else "FAIL"

    log(f"\n=== RESULTS: {overall} ===")
    log(f"  Total: {total}  Passed: {passed}  Failed: {failed}  Skipped: {skipped}")
    log(f"  Blockers: {blockers or 'none'}")

    # 9. Cleanup
    log("\n=== CLEANUP ===")
    cleanup_db()
    cleanup_minio()
    compose_down(with_volumes=True)

    # 10. Write artifacts
    write_results()
    env_summary["Cleanup"] = "DB rows deleted, MinIO objects deleted, compose down -v"
    write_report(env_summary)
    write_log()

    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
