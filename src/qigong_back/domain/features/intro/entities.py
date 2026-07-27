"""Intro video domain entities."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class IntroVideo:
    """The configured intro teaser video.

    ``object_key`` is the S3 key for the mp4 (``None`` until uploaded).
    ``telegram_file_id`` caches the Telegram file id after the first send.
    """

    object_key: str | None
    telegram_file_id: str | None


@dataclass(frozen=True, slots=True)
class IntroVideoUrl:
    """Intro teaser delivery payload for the bot."""

    telegram_file_id: str | None
    video_url: str | None
    video_url_expires_in: int | None
