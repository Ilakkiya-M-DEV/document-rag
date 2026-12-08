from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_embedding_generation_service
from app.api.schemas.embeddings import (
    EmbeddingBatchSummary,
    EmbeddingInspectionResponse,
    EmbeddingMetadata,
    EmbeddingVectorPreview,
)
from app.embeddings.generation_service import EmbeddingGenerationService

router = APIRouter(prefix="/documents", tags=["embeddings"])
VECTOR_PREVIEW_SIZE = 8


@router.post(
    "/{document_id}/embeddings",
    response_model=EmbeddingBatchSummary,
    summary="Generate and persist embeddings for a document's chunks",
)
def generate_embeddings(
    document_id: str,
    service: Annotated[
        EmbeddingGenerationService, Depends(get_embedding_generation_service)
    ],
) -> EmbeddingBatchSummary:
    return EmbeddingBatchSummary.from_batch(service.generate(document_id))


@router.get(
    "/{document_id}/embeddings",
    response_model=EmbeddingInspectionResponse,
    summary="Inspect embedding metadata for a document",
)
def inspect_embeddings(
    document_id: str,
    service: Annotated[
        EmbeddingGenerationService, Depends(get_embedding_generation_service)
    ],
) -> EmbeddingInspectionResponse:
    summary, records = service.inspect(document_id)
    return EmbeddingInspectionResponse(
        summary=EmbeddingBatchSummary.from_batch(summary),
        embeddings=[EmbeddingMetadata.from_record(record) for record in records],
    )


@router.get(
    "/{document_id}/embeddings/{embedding_id}",
    response_model=EmbeddingVectorPreview,
    summary="Inspect one embedding and a short vector preview",
)
def inspect_embedding(
    document_id: str,
    embedding_id: str,
    service: Annotated[
        EmbeddingGenerationService, Depends(get_embedding_generation_service)
    ],
) -> EmbeddingVectorPreview:
    record, chunk_text = service.get_embedding(document_id, embedding_id)
    return EmbeddingVectorPreview(
        embedding=EmbeddingMetadata.from_record(record),
        chunk_text=chunk_text,
        vector_dimension=len(record.vector),
        vector_preview=record.vector[:VECTOR_PREVIEW_SIZE],
    )
