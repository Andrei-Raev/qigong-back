"""Admin API key authentication."""

from fastapi import Depends, Header, HTTPException, status

from qigong_back.infra.config import Settings, get_settings


async def require_admin(
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
    settings: Settings = Depends(get_settings),
) -> None:
    """Reject requests without a valid admin API key."""
    if x_admin_key is None or x_admin_key != settings.admin.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing admin API key",
        )
