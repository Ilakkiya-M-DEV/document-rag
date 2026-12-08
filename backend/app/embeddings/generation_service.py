import logging
from typing import Protocol

from app.chunking.models import TextChunk
from app.embeddings.exceptions import ChunksNotReady, InvalidEmbeddingInput
from app.embeddings.models import EmbeddingBatch, EmbeddingRecord
from app.embeddings.service import EmbeddingService
from app.embeddings.storage import LocalEmbeddingArtifactStore
from app.ingestion.exceptions import DocumentNotFound
from app.ingestion.models import DocumentRecord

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
        artifact_store: LocalEmbeddingArtifactStore,
    ) -> None:
        self.documents = documents
        self.chunks = chunks
        self.embeddings = embeddings
        self.artifact_store = artifact_store

    def generate(self, document_id: str) -> EmbeddingBatch:
        self.documents.get_document(document_id)
        chunk_status, chunks = self.chunks.list_chunks(document_id)
        if chunk_status != "completed" or not chunks:
            raise ChunksNotReady("Generate document chunks before requesting embeddings.")
        if any(chunk.document_id != document_id for chunk in chunks):
            raise InvalidEmbeddingInput("Chunks must belong to the requested document.")

        records = self.embeddings.embed_chunks(chunks)
        self.artifact_store.write(document_id, records)
        info = self.embeddings.model_info()
        result = EmbeddingBatch(
            document_id=document_id,
            chunks_processed=len(chunks),
            embedding_count=len(records),
            embedding_model=info.model_name,
            embedding_dimension=info.embedding_dimension,
            max_seq_length=info.max_seq_length,
            truncated_chunk_count=0,
            processing_status="completed",
        )
        logger.info(
            "document_embeddings_generated",
            extra={
                "event": "embeddings.generated",
                "document_id": document_id,
                "embedding_count": result.embedding_count,
                "embedding_model": result.embedding_model,
                "embedding_dimension": result.embedding_dimension,
            },
        )
        return result

    def inspect(self, document_id: str) -> tuple[EmbeddingBatch, list[EmbeddingRecord]]:
        self.documents.get_document(document_id)
        records = self.artifact_store.read(document_id) or []
        if records:
            first = records[0]
            summary = EmbeddingBatch(
                document_id=document_id,
                chunks_processed=len(records),
                embedding_count=len(records),
                embedding_model=first.embedding_model,
                embedding_dimension=first.embedding_dimension,
                max_seq_length=first.max_seq_length,
                truncated_chunk_count=0,
                processing_status="completed",
            )
        else:
            summary = EmbeddingBatch(
                document_id=document_id,
                chunks_processed=0,
                embedding_count=0,
                embedding_model=self.embeddings.model_name,
                embedding_dimension=None,
                max_seq_length=None,
                truncated_chunk_count=0,
                processing_status="not_started",
            )
        return summary, records

    def get_embedding(self, document_id: str, embedding_id: str) -> tuple[EmbeddingRecord, str]:
        self.documents.get_document(document_id)
        records = self.artifact_store.read(document_id) or []
        for record in records:
            if record.embedding_id == embedding_id:
                _, chunks = self.chunks.list_chunks(document_id)
                chunk = next((item for item in chunks if item.chunk_id == record.chunk_id), None)
                if chunk is not None:
                    return record, chunk.text
                break
        raise DocumentNotFound("Embedding not found.")
