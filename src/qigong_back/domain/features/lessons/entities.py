"""Lesson domain entities."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Lesson:
    """Lesson available for practice."""

    id: UUID
    title: str
    description: str | None
    order_index: int
