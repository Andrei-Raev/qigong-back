"""Media domain exceptions."""

from qigong_back.domain.features.media.entities import MediaResourceType


class UnsupportedMediaResourceTypeError(Exception):
    """Raised when resource_type is not recognized."""

    def __init__(self, resource_type: str) -> None:
        """Store the invalid resource type."""
        self.resource_type = resource_type
        super().__init__(f"Unsupported media resource type: {resource_type}")


class MediaParentIdRequiredError(Exception):
    """Raised when parent_id is required but missing."""

    def __init__(self, resource_type: MediaResourceType) -> None:
        """Store the resource type that requires parent_id."""
        self.resource_type = resource_type
        super().__init__(f"parent_id is required for {resource_type.value}")
