"""Legal document domain entities."""

from dataclasses import dataclass

# Allowed legal document keys and their Russian display titles.
DOCUMENT_TITLES: dict[str, str] = {
    "offer": "Публичная оферта",
    "privacy": "Политика конфиденциальности",
    "consent": "Согласие на обработку персональных данных",
}


@dataclass(frozen=True, slots=True)
class LegalDocument:
    """A legal PDF stored in object storage, keyed by a stable string id."""

    key: str
    object_key: str


@dataclass(frozen=True, slots=True)
class LegalDocumentUrl:
    """A legal document with its presigned GET URL for client display."""

    key: str
    title: str
    url: str
