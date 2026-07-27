"""Public legal document endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from qigong_back.application.dependencies import get_legal_document_service
from qigong_back.domain.features.documents.services import LegalDocumentService
from qigong_back.presentation.api.schemas.documents import LegalDocumentResponse

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[LegalDocumentResponse])
async def list_documents(
    service: Annotated[LegalDocumentService, Depends(get_legal_document_service)],
) -> list[LegalDocumentResponse]:
    """Return presigned URLs for every uploaded legal document (public)."""
    documents = await service.list_document_urls()
    return [LegalDocumentResponse.model_validate(document) for document in documents]
