"""Business services for legal documents."""

from qigong_back.domain.features.documents.entities import DOCUMENT_TITLES, LegalDocumentUrl
from qigong_back.domain.features.documents.exceptions import (
    InvalidDocumentKeyError,
    LegalDocumentNotFoundError,
)
from qigong_back.domain.features.documents.repositories import LegalDocumentRepository
from qigong_back.domain.features.documents.storage import LegalDocumentUrlSigner
from qigong_back.domain.features.media.entities import MediaUrl


class LegalDocumentService:
    """Legal document use cases."""

    def __init__(
        self,
        repo: LegalDocumentRepository,
        url_signer: LegalDocumentUrlSigner,
        url_expires_seconds: int,
    ) -> None:
        """Initialize service with repository and URL signer."""
        self._repo = repo
        self._url_signer = url_signer
        self._url_expires_seconds = url_expires_seconds

    async def list_document_urls(self) -> list[LegalDocumentUrl]:
        """Return presigned URLs for every uploaded legal document.

        Documents without an uploaded PDF are omitted; the response only lists
        documents that actually resolve to an object.
        """
        documents = await self._repo.list_documents()
        result: list[LegalDocumentUrl] = []
        for document in documents:
            title = DOCUMENT_TITLES.get(document.key)
            if title is None:
                continue
            url = self._url_signer.create_presigned_get_url(
                document.object_key,
                self._url_expires_seconds,
            )
            result.append(LegalDocumentUrl(key=document.key, title=title, url=url))
        return result

    async def get_object_key(self, key: str) -> str:
        """Return the object key for a document key or raise if unset."""
        if key not in DOCUMENT_TITLES:
            raise InvalidDocumentKeyError
        document = await self._repo.get_by_key(key)
        if document is None:
            raise LegalDocumentNotFoundError
        return document.object_key

    async def get_media_url(self, key: str) -> MediaUrl:
        """Return a presigned GET URL for a single legal document."""
        object_key = await self.get_object_key(key)
        url = self._url_signer.create_presigned_get_url(
            object_key,
            self._url_expires_seconds,
        )
        return MediaUrl(url=url, expires_in=self._url_expires_seconds)
