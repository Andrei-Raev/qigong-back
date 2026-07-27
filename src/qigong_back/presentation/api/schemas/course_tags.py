"""Course tag API schemas."""

from pydantic import BaseModel, ConfigDict


class CourseTagResponse(BaseModel):
    """Course tag returned by the public API."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    label: str
    order_index: int
