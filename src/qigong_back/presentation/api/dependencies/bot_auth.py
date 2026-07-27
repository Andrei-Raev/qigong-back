"""Telegram bot service authentication."""

from fastapi import Depends, Header, HTTPException, status

from qigong_back.infra.config import Settings, get_settings


async def require_bot(
    x_bot_key: str | None = Header(default=None, alias="X-Bot-Key"),
    settings: Settings = Depends(get_settings),
) -> None:
    """Reject requests without a valid Telegram bot service key."""
    if x_bot_key is None or x_bot_key != settings.bot.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing bot service key",
        )
