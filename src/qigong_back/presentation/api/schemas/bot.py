"""Bot service (X-Bot-Key) API schemas."""

from pydantic import BaseModel, ConfigDict


class IntroVideoResponse(BaseModel):
    """Intro teaser delivery payload for the bot."""

    model_config = ConfigDict(from_attributes=True)

    telegram_file_id: str | None
    video_url: str | None
    video_url_expires_in: int | None


class SetTelegramFileIdRequest(BaseModel):
    """Cache a Telegram file id after the first upload."""

    telegram_file_id: str
