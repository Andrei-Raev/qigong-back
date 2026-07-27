"""API dependency helpers."""

from qigong_back.presentation.api.dependencies.access import (
    require_content_access,
    require_course_content_access,
)
from qigong_back.presentation.api.dependencies.auth import (
    get_current_user_id,
    get_optional_user_id,
)

__all__ = [
    "get_current_user_id",
    "get_optional_user_id",
    "require_content_access",
    "require_course_content_access",
]
