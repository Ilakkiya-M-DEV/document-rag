from typing import Annotated

from fastapi import APIRouter, Depends, File, Response, UploadFile, status

from app.api.dependencies import get_document_service
from app.api.schemas.documents import DocumentMetadata
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post(
    "/upload",
    response_model=DocumentMetadata,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and extract a PDF or TXT document",
)
def upload_document(
    file: Annotated[UploadFile, File(description="A PDF or UTF-8 TXT document")],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentMetadata:
    record = service.upload(file.filename, file.file)
    return DocumentMetadata.from_record(record)


@router.get(
    "",
    response_model=list[DocumentMetadata],
    summary="List successfully ingested documents",
)
def list_documents(
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> list[DocumentMetadata]:
    return [DocumentMetadata.from_record(record) for record in service.list_documents()]


@router.get(
    "/{document_id}",
    response_model=DocumentMetadata,
    summary="Get document metadata and processing status",
)
def get_document(
    document_id: str,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentMetadata:
    return DocumentMetadata.from_record(service.get_document(document_id))


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a stored document and its extracted text",
)
def delete_document(
    document_id: str,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> Response:
    service.delete_document(document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
