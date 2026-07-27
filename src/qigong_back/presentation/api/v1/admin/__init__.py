"""Admin API routes (X-Admin-Key).

Content is now managed in Directus, so the admin surface is operational only:
granting/revoking subscriptions and listing subscribers / broadcasting.
"""

from fastapi import APIRouter, Depends

from qigong_back.presentation.api.dependencies.admin_auth import require_admin
from qigong_back.presentation.api.v1.admin import subscribers, subscriptions

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])
router.include_router(subscriptions.router)
router.include_router(subscribers.router)
