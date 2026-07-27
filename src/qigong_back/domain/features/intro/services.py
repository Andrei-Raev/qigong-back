"""Business services for the intro video."""

import structlog

from qigong_back.domain.features.intro.entities import IntroVideoUrl
from qigong_back.domain.features.intro.exceptions import IntroVideoNotConfiguredError
from qigong_back.domain.features.intro.repositories import IntroVideoRepository
from qigong_back.domain.features.intro.storage import IntroVideoUrlSigner
from qigong_back.domain.features.media.entities import MediaUrl

logger = structlog.get_logger()


class IntroVideoService:
    """Intro video use cases."""

    def __init__(
        self,
        repo: IntroVideoRepository,
        url_signer: IntroVideoUrlSigner,
        url_expires_seconds: int,
    ) -> None:
        """Initialize service with repository and URL signer."""
        self._repo = repo
        self._url_signer = url_signer
        self._url_expires_seconds = url_expires_seconds

    async def get_intro(self) -> IntroVideoUrl:
        """Return the intro teaser delivery payload for the bot.

        Prefers a cached Telegram file id; otherwise presigns the mp4. Both
        fields are ``None`` only when no intro mp4 has been uploaded yet — the
        caller logs that as "no intro configured", which is not a fallback.
        """
        intro = await self._repo.get()
        if intro is None or intro.object_key is None:
            logger.info("intro_not_configured")
            return IntroVideoUrl(
                telegram_file_id=None,
                video_url=None,
                video_url_expires_in=None,
            )
        if intro.telegram_file_id is not None:
            return IntroVideoUrl(
                telegram_file_id=intro.telegram_file_id,
                video_url=None,
                video_url_expires_in=None,
            )
        url = self._url_signer.create_presigned_get_url(
            intro.object_key,
            self._url_expires_seconds,
        )
        return IntroVideoUrl(
            telegram_file_id=None,
            video_url=url,
            video_url_expires_in=self._url_expires_seconds,
        )

    async def get_media_url(self) -> MediaUrl:
        """Return a presigned GET URL for the intro mp4 or raise if unset."""
        intro = await self._repo.get()
        if intro is None or intro.object_key is None:
            raise IntroVideoNotConfiguredError
        url = self._url_signer.create_presigned_get_url(
            intro.object_key,
            self._url_expires_seconds,
        )
        return MediaUrl(url=url, expires_in=self._url_expires_seconds)

    async def set_telegram_file_id(self, telegram_file_id: str) -> None:
        """Cache the Telegram file id; raise if no intro is configured."""
        updated = await self._repo.set_telegram_file_id(telegram_file_id)
        if updated is None:
            raise IntroVideoNotConfiguredError
