"""Legal document API schemas."""

from pydantic import BaseModel, ConfigDict


class LegalDocumentResponse(BaseModel):
    """A legal document with its presigned GET URL."""

    model_config = ConfigDict(from_attributes=True)

    key: str
    title: str
    url: str
