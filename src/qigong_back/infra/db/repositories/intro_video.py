"""SQLAlchemy intro video repository (read-only over Directus, singleton row)."""

from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.intro.entities import IntroVideo
from qigong_back.domain.features.intro.repositories import IntroVideoRepository
from qigong_back.infra.db.models.intro_video import INTRO_VIDEO_ID, IntroVideoModel
from qigong_back.infra.db.repositories.cms_files import DirectusFileKeyResolver


class SqlAlchemyIntroVideoRepository(IntroVideoRepository):
    """SQLAlchemy implementation of the intro video repository contract."""

    def __init__(self, session: AsyncSession, file_resolver: DirectusFileKeyResolver) -> None:
        """Initialize repository with a session and a file-key resolver."""
        self._session = session
        self._files = file_resolver

    async def get(self) -> IntroVideo | None:
        """Return the configured intro video, or ``None`` if not set up."""
        model = await self._session.get(IntroVideoModel, INTRO_VIDEO_ID)
        if model is None:
            return None
        return IntroVideo(
            object_key=await self._files.resolve(model.video),
            telegram_file_id=model.telegram_file_id,
        )

    async def set_telegram_file_id(self, telegram_file_id: str) -> IntroVideo | None:
        """Cache the Telegram file id; ``None`` if no intro is configured."""
        model = await self._session.get(IntroVideoModel, INTRO_VIDEO_ID)
        if model is None or model.video is None:
            return None
        model.telegram_file_id = telegram_file_id
        await self._session.flush()
        return IntroVideo(
            object_key=await self._files.resolve(model.video),
            telegram_file_id=model.telegram_file_id,
        )
