from app.embeddings.models import EmbeddingRecord
import math

from app.vector_store.models import (
    CollectionSummary,
    EmbeddingSpace,
    VectorSearchMatch,
    VectorSearchPage,
    VectorStorageSummary,
)


class InMemoryVectorStore:
    def __init__(self) -> None:
        self.records: dict[str, EmbeddingRecord] = {}

    def upsert_records(self, records: list[EmbeddingRecord]) -> int:
        self.records.update({record.embedding_id: record for record in records})
        return len(records)

    def replace_document(self, records: list[EmbeddingRecord]) -> int:
        if records:
            self.delete_document(records[0].document_id)
        return self.upsert_records(records)

    def get_by_ids(self, embedding_ids: list[str]) -> list[EmbeddingRecord]:
        return [self.records[item] for item in embedding_ids if item in self.records]

    def get_by_document(self, document_id: str) -> list[EmbeddingRecord]:
        return [record for record in self.records.values() if record.document_id == document_id]

    def embedding_spaces_by_document(self, document_id: str) -> list[EmbeddingSpace]:
        spaces = {
            EmbeddingSpace(
                model_name=record.embedding_model,
                model_revision=record.model_revision or "",
                embedding_dimension=record.embedding_dimension,
                sentence_transformers_version=record.sentence_transformers_version or "",
                transformers_version=record.transformers_version or "",
                torch_version=record.torch_version or "",
            )
            for record in self.get_by_document(document_id)
        }
        return list(spaces)

    def search(self, query_vector, space, document_id, top_k):
        candidates = [
            record for record in self.get_by_document(document_id)
            if EmbeddingSpace(
                record.embedding_model, record.model_revision or "", record.embedding_dimension,
                record.sentence_transformers_version or "", record.transformers_version or "",
                record.torch_version or "",
            ) == space
        ]
        ranked = sorted(
            candidates,
            key=lambda record: _cosine_distance(query_vector, record.vector),
        )[:top_k]
        results = tuple(
            VectorSearchMatch(
                embedding_id=record.embedding_id,
                document_id=record.document_id,
                chunk_id=record.chunk_id,
                metadata={
                    "document_id": record.document_id,
                    "chunk_id": record.chunk_id,
                    "chunk_index": record.chunk_index,
                    "original_filename": record.original_filename,
                },
                distance=_cosine_distance(query_vector, record.vector),
            )
            for record in ranked
        )
        name = next(
            (item.name for item in self.collection_summaries()
             if item.embedding_model == space.model_name and item.model_revision == space.model_revision),
            "test_collection",
        )
        return VectorSearchPage(name, "cosine", results)

    def delete_by_ids(self, embedding_ids: list[str]) -> int:
        count = 0
        for identifier in embedding_ids:
            if self.records.pop(identifier, None) is not None:
                count += 1
        return count

    def delete_document(self, document_id: str) -> int:
        return self.delete_by_ids(
            [record.embedding_id for record in self.get_by_document(document_id)]
        )

    def count(self) -> int:
        return len(self.records)

    def collection_summaries(self) -> list[CollectionSummary]:
        grouped: dict[tuple[str, str, int], int] = {}
        for record in self.records.values():
            key = (record.embedding_model, record.model_revision or "", record.embedding_dimension)
            grouped[key] = grouped.get(key, 0) + 1
        return [
            CollectionSummary(
                name=f"test_{index}", embedding_model=model, model_revision=revision,
                embedding_dimension=dimension, distance_metric="cosine", record_count=count,
            )
            for index, ((model, revision, dimension), count) in enumerate(grouped.items())
        ]

    def storage_summary(
        self,
        document_id: str,
        records: list[EmbeddingRecord],
        expected_chunk_ids: set[str],
    ) -> VectorStorageSummary:
        groups = {(record.embedding_model, record.model_revision, record.embedding_dimension) for record in records}
        chunk_ids = {record.chunk_id for record in records if record.document_id == document_id}
        ready = bool(records) and len(groups) == 1 and chunk_ids == expected_chunk_ids
        first = records[0] if records and len(groups) == 1 else None
        name = self.collection_summaries()[0].name if first and self.collection_summaries() else None
        return VectorStorageSummary(
            status="ready" if ready else "partial" if records else "empty",
            collection_name=name,
            stored_embedding_count=len(records),
            collection_record_count=sum(item.record_count for item in self.collection_summaries() if item.name == name),
            embedding_model=first.embedding_model if first else None,
            model_revision=first.model_revision if first else None,
            embedding_dimension=first.embedding_dimension if first else None,
            distance_metric="cosine",
        )


def _cosine_distance(first, second):
    first_norm = math.sqrt(sum(value * value for value in first))
    second_norm = math.sqrt(sum(value * value for value in second))
    if first_norm == 0 or second_norm == 0:
        return 1.0
    similarity = sum(a * b for a, b in zip(first, second, strict=True)) / (first_norm * second_norm)
    return 1 - similarity
