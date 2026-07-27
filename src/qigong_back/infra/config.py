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
    presigned_endpoint_url: str | None = None
    region: str = "us-east-1"
    access_key_id: str = "qigong"
    secret_access_key: str = "qigong-password"
    bucket_name: str = "qigong-videos"
    video_url_expires_seconds: int = 3600
    force_path_style: bool = True
    # Prefix Directus stores its files under within the bucket (STORAGE_S3_ROOT).
    # A content row's file UUID resolves to ``storage_root + filename_disk``.
    storage_root: str = "directus/"


class AuthSettings(BaseSettings):
    """Authentication settings."""

    model_config = _settings_config("AUTH_")

    jwt_secret: str = "CHANGE_ME_IN_PRODUCTION"
    jwt_algorithm: str = "HS256"
    jwt_expires_hours: int = 24 * 365


class SubscriptionSettings(BaseSettings):
    """Subscription rollout and monetization settings."""

    model_config = _settings_config("SUBSCRIPTION_")

    all_free_mode: bool = True


class AdminSettings(BaseSettings):
    """Admin API authentication."""

    model_config = _settings_config("ADMIN_")

    api_key: str = "CHANGE_ME_ADMIN_KEY"


class BotSettings(BaseSettings):
    """Trusted Telegram bot service authentication."""

    model_config = _settings_config("BOT_")

    api_key: str = "CHANGE_ME_BOT_KEY"


class SchedulerSettings(BaseSettings):
    """Background scheduler (notification sweeps) settings."""

    model_config = _settings_config("SCHEDULER_")

    # Daily job that enqueues expiry_3d notifications. Disabled under tests.
    enabled: bool = True
    # Hour of day (UTC) the daily expiry sweep runs.
    expiry_sweep_hour: int = 9


@dataclass(frozen=True, slots=True)
class Settings:
    """Grouped application settings."""

    app: AppSettings = field(default_factory=AppSettings)
    server: ServerSettings = field(default_factory=ServerSettings)
    database: DatabaseSettings = field(default_factory=DatabaseSettings)
    logging: LoggingSettings = field(default_factory=LoggingSettings)
    storage: StorageSettings = field(default_factory=StorageSettings)
    auth: AuthSettings = field(default_factory=AuthSettings)
    subscription: SubscriptionSettings = field(default_factory=SubscriptionSettings)
    admin: AdminSettings = field(default_factory=AdminSettings)
    bot: BotSettings = field(default_factory=BotSettings)
    scheduler: SchedulerSettings = field(default_factory=SchedulerSettings)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
