import logging
import math
import re
import sqlite3
from typing import Protocol

from app.chunking.models import TextChunk
from app.embeddings.exceptions import InvalidEmbeddingInput
from app.embeddings.models import EmbeddingModelInfo
from app.embeddings.service import EmbeddingService
from app.ingestion.models import DocumentRecord
from app.retrieval.exceptions import (
    IncompatibleEmbeddingSpace,
    RetrievalNotReady,
    RetrievalStorageError,
)
from app.retrieval.models import RetrievalResponse, RetrievedChunk
from app.core.config import MAX_RETRIEVAL_QUERY_LENGTH, MAX_RETRIEVAL_TOP_K
from app.vector_store.exceptions import VectorStoreError
from app.vector_store.models import EmbeddingSpace
from app.vector_store.protocol import VectorStore

logger = logging.getLogger(__name__)
class DocumentSource(Protocol):
    def get_document(self, document_id: str) -> DocumentRecord: ...


class ChunkSource(Protocol):
    def list_chunks(self, document_id: str) -> tuple[str, list[TextChunk]]: ...


class RetrievalService:
    def __init__(
        self,
        documents: DocumentSource,
        chunks: ChunkSource,
        embeddings: EmbeddingService,
        vector_store: VectorStore,
        default_top_k: int = 5,
    ) -> None:
        self.documents = documents
        self.chunks = chunks
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.default_top_k = default_top_k

    def search(
        self, document_id: str, query: str, top_k: int | None = None
    ) -> RetrievalResponse:
        validated_query = _validate_query(query)
        requested_top_k = self.default_top_k if top_k is None else top_k
        if (
            isinstance(requested_top_k, bool)
            or not isinstance(requested_top_k, int)
            or not 1 <= requested_top_k <= MAX_RETRIEVAL_TOP_K
        ):
            raise InvalidEmbeddingInput(
                f"Top-K must be between 1 and {MAX_RETRIEVAL_TOP_K}."
            )

        document = self.documents.get_document(document_id)
        try:
            chunk_status, chunks = self.chunks.list_chunks(document_id)
            if chunk_status != "completed" or not chunks:
                raise RetrievalNotReady("Generate document chunks before searching this document.")
            spaces = self.vector_store.embedding_spaces_by_document(document_id)
        except (RetrievalNotReady, VectorStoreError):
            raise
        except sqlite3.Error as error:
            raise RetrievalStorageError("Document chunks could not be read for retrieval.") from error

        if not spaces:
            raise RetrievalNotReady("Generate embeddings before searching this document.")
        if len(spaces) != 1:
            raise IncompatibleEmbeddingSpace(
                "This document has vectors from multiple embedding configurations. Regenerate its embeddings before searching."
            )

        space = spaces[0]
        model_info = self.embeddings.model_info()
        configured_space = _space_from_model_info(model_info)
        if configured_space != space:
            raise IncompatibleEmbeddingSpace(
                "The configured embedding model does not match this document's stored vectors. Restore the pinned configuration or regenerate embeddings."
            )

        query_vector, query_info = self.embeddings.embed_query(validated_query)
        query_space = _space_from_model_info(query_info)
        if query_space != space:
            raise IncompatibleEmbeddingSpace(
                "The query embedding is incompatible with this document's stored vectors."
            )
        if len(query_vector) != space.embedding_dimension or any(
            not math.isfinite(value) for value in query_vector
        ):
            raise InvalidEmbeddingInput("The query embedding has an invalid dimension or non-finite values.")

        try:
            page = self.vector_store.search(query_vector, space, document_id, requested_top_k)
        except VectorStoreError:
            raise

        chunks_by_id = {chunk.chunk_id: chunk for chunk in chunks}
        results: list[RetrievedChunk] = []
        stale_count = 0
        for match in page.results:
            chunk = chunks_by_id.get(match.chunk_id)
            if match.document_id != document_id or chunk is None or chunk.document_id != document_id:
                stale_count += 1
                continue
            results.append(_retrieved_chunk(match.embedding_id, chunk, match.distance))

        if stale_count:
            logger.warning(
                "retrieval_skipped_stale_vectors",
                extra={
                    "event": "retrieval.stale_vectors_skipped",
                    "document_id": document_id,
                    "stale_count": stale_count,
                },
            )
        return RetrievalResponse(
            query=query,
            document_id=document_id,
            document_filename=document.original_filename,
            embedding_model=space.model_name,
            model_revision=space.model_revision,
            collection_name=page.collection_name,
            distance_metric=page.distance_metric,
            requested_top_k=requested_top_k,
            result_count=len(results),
            stale_references_skipped=stale_count,
            results=tuple(results),
        )


def _validate_query(query: str) -> str:
    if not query.strip():
        raise InvalidEmbeddingInput("The search query must contain non-whitespace text.")
    if len(query) > MAX_RETRIEVAL_QUERY_LENGTH:
        raise InvalidEmbeddingInput(
            f"The search query must be {MAX_RETRIEVAL_QUERY_LENGTH} characters or fewer."
        )
    return query


def _space_from_model_info(info: EmbeddingModelInfo) -> EmbeddingSpace:
    versions = (
        info.sentence_transformers_version,
        info.transformers_version,
        info.torch_version,
    )
    if not info.model_name or not re.fullmatch(r"[0-9a-f]{40}", info.model_revision or ""):
        raise IncompatibleEmbeddingSpace("The configured embedding model revision is not immutable.")
    if any(not version for version in versions):
        raise IncompatibleEmbeddingSpace("Embedding library versions are unavailable for compatibility checks.")
    return EmbeddingSpace(
        model_name=info.model_name,
        model_revision=info.model_revision,
        embedding_dimension=info.embedding_dimension,
        sentence_transformers_version=info.sentence_transformers_version,
        transformers_version=info.transformers_version,
        torch_version=info.torch_version,
    )


def _retrieved_chunk(embedding_id: str, chunk: TextChunk, distance: float) -> RetrievedChunk:
    return RetrievedChunk(
        embedding_id=embedding_id,
        document_id=chunk.document_id,
        chunk_id=chunk.chunk_id,
        chunk_index=chunk.chunk_index,
        page_number=chunk.page_number,
        page_start=chunk.page_start,
        page_end=chunk.page_end,
        original_filename=chunk.original_filename,
        text=chunk.text,
        distance=distance,
    )
