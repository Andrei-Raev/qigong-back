"""Repository contracts for the legal documents feature (read-only over Directus)."""

from typing import Protocol

from qigong_back.domain.features.documents.entities import LegalDocument


class LegalDocumentRepository(Protocol):
    """Read contract for legal document object keys."""

    async def list_documents(self) -> list[LegalDocument]:
        """Return all configured legal documents."""

    async def get_by_key(self, key: str) -> LegalDocument | None:
        """Return a legal document by key if it has been uploaded."""
