"""Content block domain entities."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class ContentBlock:
    """CMS content block with a stable string id and JSON payload."""

    id: str
    payload: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ContentBlockImageUrl:
    """Presigned URL for a content block image."""

    url: str
    expires_in: int
