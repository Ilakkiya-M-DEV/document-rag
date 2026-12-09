from typing import Annotated

from fastapi import APIRouter, Depends, File, Response, UploadFile, status

from app.api.dependencies import (
    get_chunking_service,
    get_document_service,
    get_embedding_artifact_store,
    get_vector_store,
)
from app.api.schemas.chunks import ChunkListResponse, ChunkMetadata
from app.api.schemas.documents import DocumentMetadata
from app.chunking.service import ChunkingService
from app.embeddings.exceptions import EmbeddingStorageError
from app.embeddings.storage import EmbeddingArtifactStore
from app.services.document_service import DocumentService
from app.vector_store.exceptions import VectorStoreError
from app.vector_store.protocol import VectorStore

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
    artifacts: Annotated[
        EmbeddingArtifactStore, Depends(get_embedding_artifact_store)
    ],
    vectors: Annotated[VectorStore, Depends(get_vector_store)],
) -> Response:
    service.get_document(document_id)
    try:
        previous_artifact = artifacts.read(document_id)
    except EmbeddingStorageError:
        # A corrupt artifact should not prevent deleting the owning document.
        previous_artifact = None
    previous_vectors = vectors.get_by_document(document_id)
    try:
        vectors.delete_document(document_id)
    except Exception as delete_error:
        try:
            if previous_vectors:
                vectors.replace_document(previous_vectors)
        except Exception as restore_error:
            raise VectorStoreError(
                "Vector deletion was interrupted and its records could not be restored."
            ) from restore_error
        raise delete_error
    try:
        artifacts.delete(document_id)
        service.delete_document(document_id)
    except Exception:
        try:
            if previous_vectors:
                vectors.replace_document(previous_vectors)
        except Exception as restore_error:
            raise VectorStoreError(
                "Document deletion failed and its vector records could not be restored."
            ) from restore_error
        if previous_artifact is not None:
            try:
                artifacts.write(document_id, previous_artifact)
            except Exception as restore_error:
                raise VectorStoreError(
                    "Document deletion failed and saved embedding data could not be restored."
                ) from restore_error
        raise
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{document_id}/chunk",
    response_model=ChunkListResponse,
    summary="Split an extracted document into inspectable chunks",
)
def chunk_document(
    document_id: str,
    service: Annotated[ChunkingService, Depends(get_chunking_service)],
    vectors: Annotated[VectorStore, Depends(get_vector_store)],
) -> ChunkListResponse:
    chunks = service.chunk_document(document_id)
    vectors.delete_document(document_id)
    return ChunkListResponse(
        document_id=document_id,
        chunking_status="completed",
        total_chunks=len(chunks),
        chunks=[ChunkMetadata.from_chunk(chunk) for chunk in chunks],
    )


@router.get(
    "/{document_id}/chunks",
    response_model=ChunkListResponse,
    summary="Inspect chunks previously generated for a document",
)
def list_document_chunks(
    document_id: str,
    service: Annotated[ChunkingService, Depends(get_chunking_service)],
) -> ChunkListResponse:
    chunking_status, chunks = service.list_chunks(document_id)
    return ChunkListResponse(
        document_id=document_id,
        chunking_status=chunking_status,
        total_chunks=len(chunks),
        chunks=[ChunkMetadata.from_chunk(chunk) for chunk in chunks],
    )
