"""Shared fakes for legal documents and intro video tests."""

from qigong_back.domain.features.documents.entities import LegalDocument
from qigong_back.domain.features.documents.services import LegalDocumentService
from qigong_back.domain.features.intro.entities import IntroVideo
from qigong_back.domain.features.intro.services import IntroVideoService


class FakeUrlSigner:
    """Fake presigned-GET URL signer shared by documents and intro tests."""

    def create_presigned_get_url(self, object_key: str, expires_in: int) -> str:
        return f"https://storage.local/{object_key}?expires={expires_in}"


class FakeLegalDocumentRepository:
    """In-memory legal document repository."""

    def __init__(self, documents: dict[str, str] | None = None) -> None:
        self._documents = dict(documents or {})

    async def list_documents(self) -> list[LegalDocument]:
        return [
            LegalDocument(key=key, object_key=object_key)
            for key, object_key in sorted(self._documents.items())
        ]

    async def get_by_key(self, key: str) -> LegalDocument | None:
        object_key = self._documents.get(key)
        if object_key is None:
            return None
        return LegalDocument(key=key, object_key=object_key)

    async def set_object_key(self, key: str, object_key: str) -> LegalDocument:
        self._documents[key] = object_key
        return LegalDocument(key=key, object_key=object_key)


class FakeIntroVideoRepository:
    """In-memory singleton intro video repository."""

    def __init__(self, intro: IntroVideo | None = None) -> None:
        self._intro = intro

    async def get(self) -> IntroVideo | None:
        return self._intro

    async def set_object_key(self, object_key: str) -> IntroVideo:
        self._intro = IntroVideo(object_key=object_key, telegram_file_id=None)
        return self._intro

    async def set_telegram_file_id(self, telegram_file_id: str) -> IntroVideo | None:
        if self._intro is None or self._intro.object_key is None:
            return None
        self._intro = IntroVideo(
            object_key=self._intro.object_key,
            telegram_file_id=telegram_file_id,
        )
        return self._intro


def document_service(documents: dict[str, str] | None = None) -> LegalDocumentService:
    """Build a LegalDocumentService backed by in-memory fakes."""
    return LegalDocumentService(
        repo=FakeLegalDocumentRepository(documents),
        url_signer=FakeUrlSigner(),
        url_expires_seconds=900,
    )


def intro_service(intro: IntroVideo | None = None) -> IntroVideoService:
    """Build an IntroVideoService backed by in-memory fakes."""
    return IntroVideoService(
        repo=FakeIntroVideoRepository(intro),
        url_signer=FakeUrlSigner(),
        url_expires_seconds=900,
    )
