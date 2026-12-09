"""Chroma adapter for externally generated, provenance-tagged vectors."""

import logging
import math
import re
from typing import Any

from app.embeddings.models import EmbeddingRecord
from app.vector_store.exceptions import VectorStoreError
from app.vector_store.models import (
    CollectionSummary,
    EmbeddingSpace,
    VectorSearchMatch,
    VectorSearchPage,
    VectorStorageSummary,
)

logger = logging.getLogger(__name__)

def embedding_space_from_record(record: EmbeddingRecord) -> EmbeddingSpace:
    values = (
        record.embedding_model,
        record.model_revision,
        record.sentence_transformers_version,
        record.transformers_version,
        record.torch_version,
    )
    if any(not value for value in values):
        raise VectorStoreError(
            "Embedding model revision and library provenance are required for vector storage."
        )
    if not re.fullmatch(r"[0-9a-f]{40}", record.model_revision or ""):
        raise VectorStoreError("Vector storage requires a 40-character immutable model revision.")
    if record.embedding_dimension < 1:
        raise VectorStoreError("Embedding dimension must be positive.")
    return EmbeddingSpace(
        model_name=record.embedding_model,
        model_revision=record.model_revision or "",
        embedding_dimension=record.embedding_dimension,
        sentence_transformers_version=record.sentence_transformers_version or "",
        transformers_version=record.transformers_version or "",
        torch_version=record.torch_version or "",
    )


class ChromaVectorStore:
    """One persistent Chroma client shared by request-scoped service objects."""

    def __init__(
        self,
        client: Any,
        collection_prefix: str = "document_chunks",
        distance_metric: str = "cosine",
    ) -> None:
        self.client = client
        self.collection_prefix = collection_prefix
        self.distance_metric = distance_metric

    def upsert_records(self, records: list[EmbeddingRecord]) -> int:
        if not records:
            return 0
        space = _validate_records(records)
        try:
            collection = self._collection(space)
            collection.upsert(
                ids=[record.embedding_id for record in records],
                embeddings=[record.vector for record in records],
                metadatas=[_record_metadata(record) for record in records],
            )
            return len(records)
        except VectorStoreError:
            raise
        except Exception as error:
            logger.error(
                "chroma_upsert_failed",
                extra={"event": "vectors.upsert_failed", "error_type": type(error).__name__},
            )
            raise VectorStoreError("Embedding vectors could not be saved to persistent storage.") from error

    def replace_document(self, records: list[EmbeddingRecord]) -> int:
        if not records:
            raise VectorStoreError("Cannot replace document vectors with an empty record set.")
        _validate_records(records)
        if any(record.document_id != records[0].document_id for record in records):
            raise VectorStoreError("Document replacement must contain records for exactly one document.")
        self.upsert_records(records)
        keep_ids = {record.embedding_id for record in records}
        try:
            for name in self._collection_names():
                collection = self._existing_collection(name)
                found = collection.get(
                    where={"document_id": records[0].document_id},
                    include=["metadatas"],
                )
                stale_ids = [identifier for identifier in found.get("ids", []) if identifier not in keep_ids]
                if stale_ids:
                    collection.delete(ids=stale_ids)
            return len(records)
        except Exception as error:
            logger.error(
                "chroma_document_reconcile_failed",
                extra={"event": "vectors.reconcile_failed", "document_id": records[0].document_id,
                       "error_type": type(error).__name__},
            )
            raise VectorStoreError(
                "New vectors were saved, but obsolete vectors could not be reconciled. Retry embedding generation."
            ) from error

    def get_by_ids(self, embedding_ids: list[str]) -> list[EmbeddingRecord]:
        if not embedding_ids:
            return []
        records: list[EmbeddingRecord] = []
        try:
            for name in self._collection_names():
                collection = self._existing_collection(name)
                response = collection.get(
                    ids=embedding_ids,
                    include=["embeddings", "metadatas"],
                )
                records.extend(_records_from_response(response))
            return records
        except Exception as error:
            raise VectorStoreError("Stored embeddings could not be read.") from error

    def get_by_document(self, document_id: str) -> list[EmbeddingRecord]:
        records: list[EmbeddingRecord] = []
        try:
            for name in self._collection_names():
                collection = self._existing_collection(name)
                response = collection.get(
                    where={"document_id": document_id},
                    include=["embeddings", "metadatas"],
                )
                records.extend(_records_from_response(response))
            return records
        except Exception as error:
            raise VectorStoreError("Document embeddings could not be read from persistent storage.") from error

    def embedding_spaces_by_document(self, document_id: str) -> list[EmbeddingSpace]:
        spaces: dict[str, EmbeddingSpace] = {}
        try:
            for name in self._collection_names():
                collection = self._existing_collection(name)
                response = collection.get(
                    where={"document_id": document_id},
                    include=["metadatas"],
                )
                if response.get("ids"):
                    space = _space_from_metadata(collection.metadata or {})
                    spaces[space.identity] = space
            return list(spaces.values())
        except VectorStoreError:
            raise
        except Exception as error:
            raise VectorStoreError("Document embedding compatibility could not be read.") from error

    def search(
        self,
        query_vector: list[float],
        space: EmbeddingSpace,
        document_id: str,
        top_k: int,
    ) -> VectorSearchPage:
        if top_k < 1:
            raise VectorStoreError("Top-K must be a positive integer.")
        if len(query_vector) != space.embedding_dimension or any(
            not math.isfinite(value) for value in query_vector
        ):
            raise VectorStoreError("The query vector has an invalid dimension or non-finite values.")
        name = self.collection_name(space)
        try:
            collection = self._existing_collection(name)
            count = collection.count()
            if count == 0:
                return VectorSearchPage(name, str(collection.metadata["distance_metric"]), ())
            response = collection.query(
                query_embeddings=[query_vector],
                n_results=min(top_k, count),
                where={"document_id": document_id},
                include=["metadatas", "distances"],
            )
            ids = response.get("ids", [[]])[0]
            metadatas = response.get("metadatas", [[]])[0]
            distances = response.get("distances", [[]])[0]
            results = tuple(
                VectorSearchMatch(
                    embedding_id=identifier,
                    document_id=str(metadata["document_id"]),
                    chunk_id=str(metadata["chunk_id"]),
                    metadata={key: value for key, value in metadata.items() if value is not None},
                    distance=float(distance),
                )
                for identifier, metadata, distance in zip(ids, metadatas, distances, strict=True)
            )
            if any(not math.isfinite(item.distance) for item in results):
                raise VectorStoreError("Chroma returned a non-finite vector distance.")
            return VectorSearchPage(
                collection_name=name,
                distance_metric=str(collection.metadata["distance_metric"]),
                results=results,
            )
        except VectorStoreError:
            raise
        except Exception as error:
            logger.error(
                "chroma_search_failed",
                extra={"event": "vectors.search_failed", "error_type": type(error).__name__},
            )
            raise VectorStoreError("The compatible vector collection could not be searched.") from error

    def delete_by_ids(self, embedding_ids: list[str]) -> int:
        if not embedding_ids:
            return 0
        deleted = 0
        try:
            for name in self._collection_names():
                collection = self._existing_collection(name)
                found = collection.get(ids=embedding_ids, include=["metadatas"])
                ids = found.get("ids", [])
                if ids:
                    collection.delete(ids=ids)
                    deleted += len(ids)
            return deleted
        except Exception as error:
            raise VectorStoreError("Selected embeddings could not be deleted.") from error

    def delete_document(self, document_id: str) -> int:
        deleted = 0
        try:
            for name in self._collection_names():
                collection = self._existing_collection(name)
                found = collection.get(where={"document_id": document_id}, include=["metadatas"])
                ids = found.get("ids", [])
                if ids:
                    collection.delete(ids=ids)
                    deleted += len(ids)
            return deleted
        except Exception as error:
            raise VectorStoreError("Document embeddings could not be deleted from persistent storage.") from error

    def count(self) -> int:
        try:
            return sum(
                self._existing_collection(name).count()
                for name in self._collection_names()
            )
        except Exception as error:
            raise VectorStoreError("Vector collection counts could not be read.") from error

    def collection_summaries(self) -> list[CollectionSummary]:
        summaries: list[CollectionSummary] = []
        try:
            for name in self._collection_names():
                collection = self._existing_collection(name)
                metadata = collection.metadata or {}
                summaries.append(
                    CollectionSummary(
                        name=name,
                        embedding_model=str(metadata["model_name"]),
                        model_revision=str(metadata["model_revision"]),
                        embedding_dimension=int(metadata["embedding_dimension"]),
                        distance_metric=str(metadata["distance_metric"]),
                        record_count=collection.count(),
                    )
                )
            return summaries
        except Exception as error:
            raise VectorStoreError("Vector collection information could not be read.") from error

    def storage_summary(
        self,
        document_id: str,
        records: list[EmbeddingRecord],
        expected_chunk_ids: set[str],
    ) -> VectorStorageSummary:
        collections = self.collection_summaries()
        names = {
            self.collection_name(embedding_space_from_record(record))
            for record in records
        }
        name = next(iter(names)) if len(names) == 1 else None
        collection = next((item for item in collections if item.name == name), None)
        chunk_ids = {record.chunk_id for record in records if record.document_id == document_id}
        stale = any(record.document_id != document_id or record.chunk_id not in expected_chunk_ids for record in records)
        status = "empty" if not records else "ready"
        if records and (stale or chunk_ids != expected_chunk_ids or len(names) != 1):
            status = "partial"
        active_record = records[0] if records and len(names) == 1 else None
        return VectorStorageSummary(
            status=status,
            collection_name=name,
            stored_embedding_count=len(records),
            collection_record_count=collection.record_count if collection else 0,
            embedding_model=active_record.embedding_model if active_record else None,
            model_revision=active_record.model_revision if active_record else None,
            embedding_dimension=active_record.embedding_dimension if active_record else None,
            distance_metric=(collection.metadata or {}).get("distance_metric", self.distance_metric)
            if collection else self.distance_metric,
        )

    def collection_name(self, space: EmbeddingSpace) -> str:
        return f"{self.collection_prefix}_{space.identity[:16]}"

    def _collection(self, space: EmbeddingSpace) -> Any:
        name = self.collection_name(space)
        metadata = space.metadata(self.distance_metric)
        try:
            collection = self.client.get_or_create_collection(
                name=name,
                metadata=metadata,
                configuration={"hnsw": {"space": self.distance_metric}},
                embedding_function=None,
            )
        except Exception as error:
            logger.error(
                "chroma_collection_initialization_failed",
                extra={"event": "vectors.collection_initialization_failed", "error_type": type(error).__name__},
            )
            raise VectorStoreError("The compatible vector collection could not be initialized.") from error
        self._validate_collection(collection, space, metadata)
        return collection

    def _existing_collection(self, name: str) -> Any:
        collection = self.client.get_collection(name=name, embedding_function=None)
        metadata = collection.metadata or {}
        try:
            space = EmbeddingSpace(
                model_name=str(metadata["model_name"]),
                model_revision=str(metadata["model_revision"]),
                embedding_dimension=int(metadata["embedding_dimension"]),
                sentence_transformers_version=str(metadata["sentence_transformers_version"]),
                transformers_version=str(metadata["transformers_version"]),
                torch_version=str(metadata["torch_version"]),
            )
            metric = str(metadata["distance_metric"])
        except (KeyError, TypeError, ValueError) as error:
            raise VectorStoreError("A Chroma collection is missing embedding provenance.") from error
        if self.collection_name(space) != name:
            raise VectorStoreError("A Chroma collection name does not match its embedding provenance.")
        self._validate_collection(collection, space, space.metadata(metric))
        return collection

    def _validate_collection(
        self,
        collection: Any,
        space: EmbeddingSpace,
        expected_metadata: dict[str, str | int],
    ) -> None:
        actual_metadata = collection.metadata or {}
        if any(actual_metadata.get(key) != value for key, value in expected_metadata.items()):
            raise VectorStoreError("The existing Chroma collection has incompatible embedding provenance.")
        configuration = getattr(collection, "configuration", {}) or {}
        hnsw_configuration = configuration.get("hnsw", {}) if isinstance(configuration, dict) else {}
        actual_metric = hnsw_configuration.get("space") if isinstance(hnsw_configuration, dict) else None
        if actual_metric is None:
            actual_metric = actual_metadata.get(
                "hnsw:space", expected_metadata["distance_metric"]
            )
        expected_metric = str(expected_metadata["distance_metric"])
        if actual_metric != expected_metric:
            raise VectorStoreError("The existing Chroma collection uses a different distance metric.")
        existing_dimension = getattr(collection, "dimension", None)
        if existing_dimension is not None and existing_dimension != space.embedding_dimension:
            raise VectorStoreError("The existing Chroma collection has an incompatible vector dimension.")

    def _collection_names(self) -> list[str]:
        entries = self.client.list_collections()
        names = [entry if isinstance(entry, str) else entry.name for entry in entries]
        return [name for name in names if name.startswith(f"{self.collection_prefix}_")]


def _validate_records(records: list[EmbeddingRecord]) -> EmbeddingSpace:
    space = embedding_space_from_record(records[0])
    identifiers: set[str] = set()
    chunks: set[tuple[str, str]] = set()
    for record in records:
        if embedding_space_from_record(record) != space:
            raise VectorStoreError("One vector operation cannot mix incompatible embedding spaces.")
        if not record.embedding_id or record.embedding_id in identifiers:
            raise VectorStoreError("Embedding IDs must be non-empty and unique within a batch.")
        identifiers.add(record.embedding_id)
        if not record.document_id or not record.chunk_id:
            raise VectorStoreError("Vector records must reference a document and chunk.")
        chunk_key = (record.document_id, record.chunk_id)
        if chunk_key in chunks:
            raise VectorStoreError("A vector batch cannot contain duplicate document chunks.")
        chunks.add(chunk_key)
        if len(record.vector) != record.embedding_dimension or any(
            isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
            for value in record.vector
        ):
            raise VectorStoreError("Embedding vectors must have the declared dimension and finite values.")
    return space


def _space_from_metadata(metadata: dict[str, Any]) -> EmbeddingSpace:
    try:
        space = EmbeddingSpace(
            model_name=str(metadata["model_name"]),
            model_revision=str(metadata["model_revision"]),
            embedding_dimension=int(metadata["embedding_dimension"]),
            sentence_transformers_version=str(metadata["sentence_transformers_version"]),
            transformers_version=str(metadata["transformers_version"]),
            torch_version=str(metadata["torch_version"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise VectorStoreError("A Chroma collection is missing embedding provenance.") from error
    if metadata.get("embedding_space_id") != space.identity:
        raise VectorStoreError("A Chroma collection has invalid embedding-space identity metadata.")
    return space


def _record_metadata(record: EmbeddingRecord) -> dict[str, str | int | float | bool]:
    values: dict[str, str | int | float | bool | None] = {
        "document_id": record.document_id,
        "chunk_id": record.chunk_id,
        "chunk_index": record.chunk_index,
        "page_number": record.page_number,
        "page_start": record.page_start,
        "page_end": record.page_end,
        "original_filename": record.original_filename,
        "model_name": record.embedding_model,
        "model_revision": record.model_revision,
        "embedding_dimension": record.embedding_dimension,
        "max_seq_length": record.max_seq_length,
        "token_count": record.token_count,
        "generated_at": record.generated_at,
        "sentence_transformers_version": record.sentence_transformers_version,
        "transformers_version": record.transformers_version,
        "torch_version": record.torch_version,
    }
    return {key: value for key, value in values.items() if value is not None}


def _records_from_response(response: dict[str, Any]) -> list[EmbeddingRecord]:
    ids = response.get("ids", [])
    metadatas = response.get("metadatas", [])
    embeddings = response.get("embeddings", [])
    if hasattr(embeddings, "tolist"):
        embeddings = embeddings.tolist()
    records: list[EmbeddingRecord] = []
    for identifier, metadata, vector in zip(ids, metadatas, embeddings, strict=True):
        if metadata is None or vector is None:
            continue
        records.append(
            EmbeddingRecord(
                embedding_id=identifier,
                chunk_id=str(metadata["chunk_id"]),
                document_id=str(metadata["document_id"]),
                chunk_index=int(metadata["chunk_index"]),
                page_number=metadata.get("page_number"),
                page_start=metadata.get("page_start"),
                page_end=metadata.get("page_end"),
                original_filename=str(metadata["original_filename"]),
                embedding_model=str(metadata["model_name"]),
                embedding_dimension=int(metadata["embedding_dimension"]),
                max_seq_length=int(metadata["max_seq_length"]),
                token_count=int(metadata["token_count"]),
                vector=[float(value) for value in vector],
                generated_at=str(metadata["generated_at"]),
                model_revision=metadata.get("model_revision"),
                sentence_transformers_version=metadata.get("sentence_transformers_version"),
                transformers_version=metadata.get("transformers_version"),
                torch_version=metadata.get("torch_version"),
            )
        )
    return records
