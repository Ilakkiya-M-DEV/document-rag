from typing import Protocol

from app.embeddings.models import EmbeddingRecord
from app.vector_store.models import (
    CollectionSummary,
    EmbeddingSpace,
    VectorSearchPage,
    VectorStorageSummary,
)


class VectorStore(Protocol):
    def upsert_records(self, records: list[EmbeddingRecord]) -> int: ...

    def replace_document(self, records: list[EmbeddingRecord]) -> int: ...

    def get_by_ids(self, embedding_ids: list[str]) -> list[EmbeddingRecord]: ...

    def get_by_document(self, document_id: str) -> list[EmbeddingRecord]: ...

    def embedding_spaces_by_document(self, document_id: str) -> list[EmbeddingSpace]: ...

    def search(
        self,
        query_vector: list[float],
        space: EmbeddingSpace,
        document_id: str,
        top_k: int,
    ) -> VectorSearchPage: ...

    def delete_by_ids(self, embedding_ids: list[str]) -> int: ...

    def delete_document(self, document_id: str) -> int: ...

    def count(self) -> int: ...

    def collection_summaries(self) -> list[CollectionSummary]: ...

    def storage_summary(
        self,
        document_id: str,
        records: list[EmbeddingRecord],
        expected_chunk_ids: set[str],
    ) -> VectorStorageSummary: ...
