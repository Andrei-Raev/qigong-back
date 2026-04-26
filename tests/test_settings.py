"""Settings tests."""

from pytest import MonkeyPatch

from qigong_back.infra.config import DatabaseSettings


def test_database_settings_reads_prefixed_environment(monkeypatch: MonkeyPatch) -> None:
    """Database settings should read DB-prefixed environment variables."""
    monkeypatch.setenv("DB_URL", "postgresql+asyncpg://user:pass@localhost:5432/test")

    settings = DatabaseSettings()

    assert settings.url == "postgresql+asyncpg://user:pass@localhost:5432/test"
