import logging
from typing import Protocol

from app.chunking.models import TextChunk
from app.embeddings.exceptions import ChunksNotReady, InvalidEmbeddingInput
from app.embeddings.models import EmbeddingBatch, EmbeddingRecord
from app.embeddings.service import EmbeddingService
from app.ingestion.exceptions import DocumentNotFound
from app.ingestion.models import DocumentRecord
from app.vector_store.models import VectorStorageSummary
from app.vector_store.protocol import VectorStore

logger = logging.getLogger(__name__)


class DocumentSource(Protocol):
    def get_document(self, document_id: str) -> DocumentRecord: ...


class ChunkSource(Protocol):
    def list_chunks(self, document_id: str) -> tuple[str, list[TextChunk]]: ...


class EmbeddingGenerationService:
    def __init__(
        self,
        documents: DocumentSource,
        chunks: ChunkSource,
        embeddings: EmbeddingService,
        vector_store: VectorStore,
    ) -> None:
        self.documents = documents
        self.chunks = chunks
        self.embeddings = embeddings
        self.vector_store = vector_store

    def generate(self, document_id: str) -> EmbeddingBatch:
        self.documents.get_document(document_id)
        chunk_status, chunks = self.chunks.list_chunks(document_id)
        if chunk_status != "completed" or not chunks:
            raise ChunksNotReady("Generate document chunks before requesting embeddings.")
        if any(chunk.document_id != document_id for chunk in chunks):
            raise InvalidEmbeddingInput("Chunks must belong to the requested document.")

        records = self.embeddings.embed_chunks(chunks)
        self.vector_store.replace_document(records)
        storage = self.vector_store.storage_summary(
            document_id, records, {chunk.chunk_id for chunk in chunks}
        )
        result = _batch_from_records(document_id, records, storage, "completed")
        logger.info(
            "document_embeddings_generated",
            extra={
                "event": "embeddings.generated",
                "document_id": document_id,
                "embedding_count": result.embedding_count,
                "embedding_model": result.embedding_model,
                "model_revision": result.model_revision,
                "embedding_dimension": result.embedding_dimension,
                "collection_name": result.collection_name,
            },
        )
        return result

    def inspect(self, document_id: str) -> tuple[EmbeddingBatch, list[EmbeddingRecord]]:
        self.documents.get_document(document_id)
        chunk_status, chunks = self.chunks.list_chunks(document_id)
        expected_chunk_ids = {chunk.chunk_id for chunk in chunks} if chunk_status == "completed" else set()
        stored_records = self.vector_store.get_by_document(document_id)
        records = [record for record in stored_records if record.chunk_id in expected_chunk_ids]
        stale = [record for record in stored_records if record.chunk_id not in expected_chunk_ids]
        if stale:
            self.vector_store.delete_by_ids([record.embedding_id for record in stale])

        storage = self.vector_store.storage_summary(document_id, records, expected_chunk_ids)
        if records:
            batch = _batch_from_records(
                document_id,
                records,
                storage,
                "completed" if storage.status == "ready" else "partial",
            )
        else:
            batch = EmbeddingBatch(
                document_id=document_id,
                chunks_processed=0,
                embedding_count=0,
                embedding_model=self.embeddings.model_name,
                model_revision=self.embeddings.model_revision,
                embedding_dimension=None,
                max_seq_length=None,
                sentence_transformers_version=None,
                transformers_version=None,
                torch_version=None,
                truncated_chunk_count=0,
                processing_status="not_started",
                vector_storage_status="empty",
                collection_name=None,
                stored_embedding_count=0,
                collection_record_count=0,
                distance_metric=storage.distance_metric,
            )
        return batch, records

    def get_embedding(self, document_id: str, embedding_id: str) -> tuple[EmbeddingRecord, str]:
        self.documents.get_document(document_id)
        chunk_status, chunks = self.chunks.list_chunks(document_id)
        record = next(
            (
                item for item in self.vector_store.get_by_ids([embedding_id])
                if item.embedding_id == embedding_id and item.document_id == document_id
            ),
            None,
        )
        if record is not None and chunk_status == "completed":
            chunk = next((item for item in chunks if item.chunk_id == record.chunk_id), None)
            if chunk is not None:
                return record, chunk.text
        raise DocumentNotFound("Embedding not found.")


def _batch_from_records(
    document_id: str,
    records: list[EmbeddingRecord],
    storage: VectorStorageSummary,
    status: str,
) -> EmbeddingBatch:
    first = records[0]
    return EmbeddingBatch(
        document_id=document_id,
        chunks_processed=len(records),
        embedding_count=len(records),
        embedding_model=first.embedding_model,
        model_revision=first.model_revision or "untracked",
        embedding_dimension=first.embedding_dimension,
        max_seq_length=first.max_seq_length,
        sentence_transformers_version=first.sentence_transformers_version,
        transformers_version=first.transformers_version,
        torch_version=first.torch_version,
        truncated_chunk_count=0,
        processing_status=status,
        vector_storage_status=storage.status,
        collection_name=storage.collection_name,
        stored_embedding_count=storage.stored_embedding_count,
        collection_record_count=storage.collection_record_count,
        distance_metric=storage.distance_metric,
    )
