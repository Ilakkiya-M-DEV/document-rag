from app.chunking.config import ChunkingConfig
from app.chunking.repository import SQLiteChunkRepository
from app.chunking.service import ChunkingService
from app.core.config import get_settings
from app.embeddings.generation_service import EmbeddingGenerationService
from app.embeddings.service import EmbeddingService
from app.embeddings.storage import LocalEmbeddingArtifactStore
from app.services.document_service import DocumentService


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
            device=settings.embedding_device,
            batch_size=settings.embedding_batch_size,
        ),
        artifact_store=get_embedding_artifact_store(),
    )


def get_embedding_artifact_store() -> LocalEmbeddingArtifactStore:
    return LocalEmbeddingArtifactStore(get_settings().embedding_storage_dir)
