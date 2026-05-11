"""Application settings loaded from environment."""

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


def _settings_config(prefix: str) -> SettingsConfigDict:
    """Build a shared pydantic-settings config."""
    return SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        env_prefix=prefix,
        extra="ignore",
    )


class AppSettings(BaseSettings):
    """Public application settings."""

    model_config = _settings_config("APP_")

    name: str = "Qigong Backend"
    version: str = "0.1.0"
    environment: Literal["local", "test", "staging", "production"] = "local"
    debug: bool = False


class ServerSettings(BaseSettings):
    """Web server settings."""

    model_config = _settings_config("SERVER_")

    host: str = "0.0.0.0"
    port: int = 8000


class DatabaseSettings(BaseSettings):
    """Database connection settings."""

    model_config = _settings_config("DB_")

    url: str = Field(
        default="postgresql+asyncpg://qigong:qigong@localhost:5432/qigong",
        description="Async SQLAlchemy URL.",
    )
    echo: bool = False
    pool_size: int = 5
    max_overflow: int = 10


class LoggingSettings(BaseSettings):
    """Structured logging settings."""

    model_config = _settings_config("LOG_")

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    json_logs: bool = Field(default=True, validation_alias="LOG_JSON")


class StorageSettings(BaseSettings):
    """S3-compatible object storage settings."""

    model_config = _settings_config("S3_")

    endpoint_url: str | None = "http://localhost:9000"
    region: str = "us-east-1"
    access_key_id: str = "qigong"
    secret_access_key: str = "qigong-password"
    bucket_name: str = "qigong-videos"
    video_url_expires_seconds: int = 3600
    force_path_style: bool = True


class AuthSettings(BaseSettings):
    """Authentication settings."""

    model_config = _settings_config("AUTH_")

    jwt_secret: str = "CHANGE_ME_IN_PRODUCTION"
    jwt_algorithm: str = "HS256"
    jwt_expires_hours: int = 24 * 365


@dataclass(frozen=True, slots=True)
class Settings:
    """Grouped application settings."""

    app: AppSettings = field(default_factory=AppSettings)
    server: ServerSettings = field(default_factory=ServerSettings)
    database: DatabaseSettings = field(default_factory=DatabaseSettings)
    logging: LoggingSettings = field(default_factory=LoggingSettings)
    storage: StorageSettings = field(default_factory=StorageSettings)
    auth: AuthSettings = field(default_factory=AuthSettings)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
