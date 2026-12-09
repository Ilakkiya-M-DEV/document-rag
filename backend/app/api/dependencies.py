from functools import lru_cache
import logging

from app.chunking.config import ChunkingConfig
from app.chunking.repository import SQLiteChunkRepository
from app.chunking.service import ChunkingService
from app.core.config import get_settings
from app.embeddings.generation_service import EmbeddingGenerationService
from app.embeddings.service import EmbeddingService
from app.embeddings.storage import EmbeddingArtifactStore, LocalEmbeddingArtifactStore
from app.retrieval.service import RetrievalService
from app.services.document_service import DocumentService
from app.vector_store.chroma_store import ChromaVectorStore
from app.vector_store.migration import EmbeddingMigrationService
from app.vector_store.protocol import VectorStore
from app.vector_store.exceptions import VectorStoreError

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_persistent_chroma_client(path: str):
    import chromadb

    return chromadb.PersistentClient(path=path)


def get_document_service() -> DocumentService:
    settings = get_settings()
    return DocumentService(
        storage_dir=settings.document_storage_dir,
        database_path=settings.document_database_path,
        max_upload_size_bytes=settings.max_upload_size_bytes,
    )


def get_chunking_service() -> ChunkingService:
    settings = get_settings()
    documents = get_document_service()
    return ChunkingService(
        documents=documents,
        repository=SQLiteChunkRepository(settings.document_database_path),
        config=ChunkingConfig(
            chunk_size_tokens=settings.chunk_size_tokens,
            chunk_overlap_tokens=settings.chunk_overlap_tokens,
        ),
    )


def get_embedding_generation_service() -> EmbeddingGenerationService:
    settings = get_settings()
    return EmbeddingGenerationService(
        documents=get_document_service(),
        chunks=get_chunking_service(),
        embeddings=EmbeddingService(
            model_name=settings.embedding_model_name,
            model_revision=settings.embedding_model_revision,
            device=settings.embedding_device,
            batch_size=settings.embedding_batch_size,
        ),
        vector_store=get_vector_store(),
    )


def get_embedding_artifact_store() -> EmbeddingArtifactStore:
    return LocalEmbeddingArtifactStore(get_settings().embedding_storage_dir)


def get_vector_store() -> VectorStore:
    settings = get_settings()
    try:
        client = _get_persistent_chroma_client(str(settings.chroma_persist_directory))
    except Exception as error:
        logger.error(
            "chroma_client_initialization_failed",
            extra={"event": "vectors.client_initialization_failed", "error_type": type(error).__name__},
        )
        raise VectorStoreError("Persistent vector storage could not be initialized.") from error
    return ChromaVectorStore(
        client=client,
        collection_prefix=settings.chroma_collection_prefix,
        distance_metric=settings.chroma_distance_metric,
    )


def get_embedding_migration_service() -> EmbeddingMigrationService:
    return EmbeddingMigrationService(
        artifacts=get_embedding_artifact_store(),
        chunks=get_chunking_service(),
        vectors=get_vector_store(),
    )


def get_retrieval_service() -> RetrievalService:
    settings = get_settings()
    return RetrievalService(
        documents=get_document_service(),
        chunks=get_chunking_service(),
        embeddings=EmbeddingService(
            model_name=settings.embedding_model_name,
            model_revision=settings.embedding_model_revision,
            device=settings.embedding_device,
            batch_size=settings.embedding_batch_size,
        ),
        vector_store=get_vector_store(),
        default_top_k=settings.retrieval_default_top_k,
    )
