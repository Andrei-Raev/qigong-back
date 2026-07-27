"""SQLAlchemy legal document repository (read-only over Directus)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from qigong_back.domain.features.documents.entities import LegalDocument
from qigong_back.domain.features.documents.repositories import LegalDocumentRepository
from qigong_back.infra.db.models.legal_document import LegalDocumentModel
from qigong_back.infra.db.repositories.cms_files import DirectusFileKeyResolver


class SqlAlchemyLegalDocumentRepository(LegalDocumentRepository):
    """SQLAlchemy implementation of the legal document repository contract."""

    def __init__(self, session: AsyncSession, file_resolver: DirectusFileKeyResolver) -> None:
        """Initialize repository with a session and a file-key resolver."""
        self._session = session
        self._files = file_resolver

    async def list_documents(self) -> list[LegalDocument]:
        """Return legal documents whose PDF resolves, ordered by key."""
        result = await self._session.scalars(
            select(LegalDocumentModel).order_by(LegalDocumentModel.key.asc()),
        )
        documents: list[LegalDocument] = []
        for model in result.all():
            object_key = await self._files.resolve(model.document)
            if object_key is not None:
                documents.append(LegalDocument(key=model.key, object_key=object_key))
        return documents

    async def get_by_key(self, key: str) -> LegalDocument | None:
        """Return a legal document by key if its PDF resolves."""
        model = await self._session.get(LegalDocumentModel, key)
        if model is None:
            return None
        object_key = await self._files.resolve(model.document)
        if object_key is None:
            return None
        return LegalDocument(key=model.key, object_key=object_key)
