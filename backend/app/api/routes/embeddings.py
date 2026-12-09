from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import (
    get_embedding_generation_service,
    get_embedding_migration_service,
    get_vector_store,
)
from app.api.schemas.embeddings import (
    EmbeddingBatchSummary,
    EmbeddingInspectionResponse,
    EmbeddingMigrationResponse,
    EmbeddingMetadata,
    EmbeddingVectorPreview,
    CollectionSummaryResponse,
    VectorStorageOverview,
    VectorStorageResponse,
)
from app.embeddings.generation_service import EmbeddingGenerationService
from app.vector_store.migration import EmbeddingMigrationService
from app.vector_store.protocol import VectorStore

router = APIRouter(prefix="/documents", tags=["embeddings"])
storage_router = APIRouter(prefix="/embeddings", tags=["vector storage"])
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
    storage = VectorStorageResponse(
        status=summary.vector_storage_status,
        collection_name=summary.collection_name,
        stored_embedding_count=summary.stored_embedding_count,
        collection_record_count=summary.collection_record_count,
        embedding_model=summary.embedding_model if records else None,
        model_revision=summary.model_revision if records else None,
        embedding_dimension=summary.embedding_dimension if records else None,
        distance_metric=summary.distance_metric,
    )
    return EmbeddingInspectionResponse(
        summary=EmbeddingBatchSummary.from_batch(summary),
        embeddings=[EmbeddingMetadata.from_record(record) for record in records],
        storage=storage,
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


@router.post(
    "/{document_id}/embeddings/migrate",
    response_model=EmbeddingMigrationResponse,
    summary="Import a compatible legacy JSON embedding artifact into Chroma",
)
def migrate_document_embeddings(
    document_id: str,
    service: Annotated[EmbeddingMigrationService, Depends(get_embedding_migration_service)],
) -> EmbeddingMigrationResponse:
    return EmbeddingMigrationResponse.from_report(service.migrate_document(document_id))


@storage_router.get(
    "/storage",
    response_model=VectorStorageOverview,
    summary="Inspect persistent vector collections",
)
def inspect_vector_storage(
    store: Annotated[VectorStore, Depends(get_vector_store)],
) -> VectorStorageOverview:
    collections = store.collection_summaries()
    return VectorStorageOverview(
        total_embedding_count=sum(collection.record_count for collection in collections),
        collections=[
            CollectionSummaryResponse(
                name=collection.name,
                embedding_model=collection.embedding_model,
                model_revision=collection.model_revision,
                embedding_dimension=collection.embedding_dimension,
                distance_metric=collection.distance_metric,
                record_count=collection.record_count,
            )
            for collection in collections
        ],
    )
