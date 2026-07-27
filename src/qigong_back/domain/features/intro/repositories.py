"""Repository contracts for the intro video feature (read-only over Directus)."""

from typing import Protocol

from qigong_back.domain.features.intro.entities import IntroVideo


class IntroVideoRepository(Protocol):
    """Read contract for the singleton intro video, plus the bot's id cache."""

    async def get(self) -> IntroVideo | None:
        """Return the configured intro video, or ``None`` if not set up."""

    async def set_telegram_file_id(self, telegram_file_id: str) -> IntroVideo | None:
        """Cache the Telegram file id; ``None`` if no intro is configured."""
