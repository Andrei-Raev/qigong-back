"""Settings tests."""

from pytest import MonkeyPatch

from qigong_back.infra.config import DatabaseSettings, StorageSettings


def test_database_settings_reads_prefixed_environment(monkeypatch: MonkeyPatch) -> None:
    """Database settings should read DB-prefixed environment variables."""
    monkeypatch.setenv("DB_URL", "postgresql+asyncpg://user:pass@localhost:5432/test")

    settings = DatabaseSettings()

    assert settings.url == "postgresql+asyncpg://user:pass@localhost:5432/test"


def test_storage_settings_reads_prefixed_environment(monkeypatch: MonkeyPatch) -> None:
    """Storage settings should read S3-prefixed environment variables."""
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://minio:9000")
    monkeypatch.setenv("S3_BUCKET_NAME", "videos")
    monkeypatch.setenv("S3_VIDEO_URL_EXPIRES_SECONDS", "900")

    settings = StorageSettings()

    assert settings.endpoint_url == "http://minio:9000"
    assert settings.bucket_name == "videos"
    assert settings.video_url_expires_seconds == 900
