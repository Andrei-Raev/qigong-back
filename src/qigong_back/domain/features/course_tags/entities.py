"""Course tag domain entities."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CourseTag:
    """Course grouping tag for catalog sections."""

    id: str
    label: str
    order_index: int
