import math
from dataclasses import replace

import pytest

from app.embeddings.models import EmbeddingRecord
from app.vector_store.chroma_store import ChromaVectorStore
from app.vector_store.exceptions import VectorStoreError
from app.vector_store.migration import EmbeddingMigrationService
from app.embeddings.storage import LocalEmbeddingArtifactStore
from tests.fakes import InMemoryVectorStore


def make_record(
    embedding_id: str = "embedding-1",
    document_id: str = "document-1",
    chunk_id: str = "chunk-1",
    revision: str = "a" * 40,
    vector: list[float] | None = None,
) -> EmbeddingRecord:
    vector = vector or [0.25, -0.5, 0.75]
    return EmbeddingRecord(
        embedding_id=embedding_id,
        chunk_id=chunk_id,
        document_id=document_id,
        chunk_index=0,
        page_number=1,
        page_start=1,
        page_end=1,
        original_filename="source.txt",
        embedding_model="test/model",
        embedding_dimension=len(vector),
        max_seq_length=256,
        token_count=4,
        vector=vector,
        generated_at="2026-12-08T12:00:00+00:00",
        model_revision=revision,
        sentence_transformers_version="5.0.0",
        transformers_version="4.0.0",
        torch_version="2.0.0",
    )


class FakeCollection:
    def __init__(self, name, metadata, configuration):
        self.name = name
        self.metadata = metadata
        self.configuration = configuration
        self.items = {}
        self.dimension = None
        self.fail_after_one = False

    def upsert(self, ids, embeddings, metadatas):
        for index, (identifier, vector, metadata) in enumerate(zip(ids, embeddings, metadatas, strict=True)):
            if self.dimension is not None and len(vector) != self.dimension:
                raise ValueError("dimension mismatch")
            self.dimension = len(vector)
            self.items[identifier] = (list(vector), dict(metadata))
            if self.fail_after_one and index == 0:
                self.fail_after_one = False
                raise RuntimeError("injected partial write")

    def get(self, ids=None, where=None, include=None):
        selected = list(self.items)
        if ids is not None:
            selected = [identifier for identifier in selected if identifier in ids]
        if where:
            selected = [
                identifier for identifier in selected
                if all(self.items[identifier][1].get(key) == value for key, value in where.items())
            ]
        response = {"ids": selected}
        if include is None or "metadatas" in include:
            response["metadatas"] = [self.items[identifier][1] for identifier in selected]
        if include is None or "embeddings" in include:
            response["embeddings"] = [self.items[identifier][0] for identifier in selected]
        return response

    def delete(self, ids):
        for identifier in ids:
            self.items.pop(identifier, None)

    def count(self):
        return len(self.items)

    def query(self, query_embeddings, n_results, where, include):
        query_vector = query_embeddings[0]
        selected = [
            (identifier, vector, metadata)
            for identifier, (vector, metadata) in self.items.items()
            if all(metadata.get(key) == value for key, value in where.items())
        ]

        def distance(item):
            vector = item[1]
            dot = sum(a * b for a, b in zip(query_vector, vector, strict=True))
            if self.configuration["hnsw"]["space"] == "cosine":
                first_norm = math.sqrt(sum(value * value for value in query_vector))
                second_norm = math.sqrt(sum(value * value for value in vector))
                return 1 - dot / (first_norm * second_norm) if first_norm and second_norm else 1.0
            if self.configuration["hnsw"]["space"] == "l2":
                return sum((a - b) ** 2 for a, b in zip(query_vector, vector, strict=True))
            return 1 - dot

        selected.sort(key=distance)
        selected = selected[:n_results]
        return {
            "ids": [[item[0] for item in selected]],
            "metadatas": [[item[2] for item in selected]],
            "distances": [[distance(item) for item in selected]],
        }


class FakeChromaClient:
    def __init__(self, collections=None):
        self.collections = collections if collections is not None else {}

    def get_or_create_collection(self, name, metadata, configuration, embedding_function):
        if name not in self.collections:
            self.collections[name] = FakeCollection(name, metadata, configuration)
        return self.collections[name]

    def list_collections(self):
        return list(self.collections)

    def get_collection(self, name, embedding_function=None):
        return self.collections[name]


def test_chroma_upsert_upserts_and_preserves_metadata_without_chunk_text():
    client = FakeChromaClient()
    store = ChromaVectorStore(client)
    record = make_record()

    assert store.upsert_records([record]) == 1
    assert store.upsert_records([replace(record, vector=[0.1, 0.2, 0.3])]) == 1
    stored = store.get_by_ids([record.embedding_id])
    collection = client.get_collection(store.collection_name(store_space(record)))

    assert stored[0].vector == [0.1, 0.2, 0.3]
    assert stored[0].model_revision == record.model_revision
    assert stored[0].chunk_id == record.chunk_id
    assert collection.metadata["distance_metric"] == "cosine"
    assert "original_filename" in collection.items[record.embedding_id][1]
    assert "documents" not in collection.items[record.embedding_id][1]
    assert store.get_by_document(record.document_id) == stored
    assert store.count() == 1


def store_space(record):
    from app.vector_store.chroma_store import embedding_space_from_record

    return embedding_space_from_record(record)


def test_model_revision_and_provenance_get_separate_collections():
    client = FakeChromaClient()
    store = ChromaVectorStore(client)

    store.upsert_records([make_record()])
    store.upsert_records([make_record(embedding_id="embedding-2", revision="b" * 40)])

    assert len(client.list_collections()) == 2
    assert store.count() == 2
    assert {item.model_revision for item in store.collection_summaries()} == {"a" * 40, "b" * 40}


def test_rejects_mixed_spaces_dimension_mismatch_and_non_finite_values():
    store = ChromaVectorStore(FakeChromaClient())
    with pytest.raises(VectorStoreError, match="cannot mix"):
        store.upsert_records([make_record(), make_record("other", revision="b" * 40)])
    with pytest.raises(VectorStoreError, match="declared dimension"):
        store.upsert_records([replace(make_record(), embedding_dimension=2)])
    with pytest.raises(VectorStoreError, match="finite"):
        store.upsert_records([make_record(vector=[1.0, math.inf, 2.0])])


def test_search_uses_explicit_embeddings_document_filter_top_k_and_distance_order():
    store = ChromaVectorStore(FakeChromaClient())
    first = make_record(vector=[1.0, 0.0, 0.0])
    second = make_record("embedding-2", chunk_id="chunk-2", vector=[0.0, 1.0, 0.0])
    other_document = make_record(
        "embedding-3", document_id="another-document", chunk_id="chunk-3", vector=[1.0, 0.0, 0.0]
    )
    store.upsert_records([first, second, other_document])

    page = store.search([1.0, 0.0, 0.0], store_space(first), first.document_id, 2)

    assert page.distance_metric == "cosine"
    assert [item.embedding_id for item in page.results] == [first.embedding_id, second.embedding_id]
    assert all(item.document_id == first.document_id for item in page.results)
    assert page.results[0].distance == pytest.approx(0.0)
    assert page.results[1].distance == pytest.approx(1.0)
    assert len(page.results) == 2


def test_search_returns_empty_for_an_empty_collection_and_rejects_invalid_vectors():
    store = ChromaVectorStore(FakeChromaClient())
    record = make_record()
    store.upsert_records([record])
    store.delete_document(record.document_id)

    page = store.search([1.0, 0.0, 0.0], store_space(record), record.document_id, 5)

    assert page.results == ()
    with pytest.raises(VectorStoreError, match="invalid dimension"):
        store.search([math.nan], store_space(record), record.document_id, 5)


def test_replaces_document_records_and_deletes_by_id_or_document():
    client = FakeChromaClient()
    store = ChromaVectorStore(client)
    first = make_record()
    second = make_record("embedding-2", chunk_id="chunk-2")
    store.replace_document([first])
    store.replace_document([second])
    assert [item.embedding_id for item in store.get_by_document(first.document_id)] == ["embedding-2"]
    assert store.delete_by_ids(["embedding-2"]) == 1
    store.upsert_records([first])
    assert store.delete_document(first.document_id) == 1
    assert store.count() == 0


def test_persistence_survives_client_recreation():
    persistent_state = {}
    store1 = ChromaVectorStore(FakeChromaClient(persistent_state))
    store1.upsert_records([make_record()])

    store2 = ChromaVectorStore(FakeChromaClient(persistent_state))

    assert store2.get_by_document("document-1")[0].embedding_id == "embedding-1"


def test_persistent_client_reopens_vectors_from_temporary_directory(tmp_path):
    chromadb = pytest.importorskip("chromadb")
    path = tmp_path / "persistent-chroma"
    first_client = chromadb.PersistentClient(path=str(path))
    first_store = ChromaVectorStore(first_client)
    record = make_record()
    first_store.upsert_records([record])

    first_client.close()
    reopened = ChromaVectorStore(chromadb.PersistentClient(path=str(path)))

    assert reopened.get_by_ids([record.embedding_id]) == [record]
    spaces = reopened.embedding_spaces_by_document(record.document_id)
    assert spaces == [store_space(record)]
    search_page = reopened.search(record.vector, spaces[0], record.document_id, 5)
    assert [item.embedding_id for item in search_page.results] == [record.embedding_id]
    assert search_page.distance_metric == "cosine"


def test_failed_partial_write_is_safe_to_retry():
    client = FakeChromaClient()
    store = ChromaVectorStore(client)
    collection = store._collection(store_space(make_record()))
    collection.fail_after_one = True
    first = make_record()
    second = make_record("embedding-2", chunk_id="chunk-2")

    with pytest.raises(VectorStoreError, match="could not be saved"):
        store.replace_document([first, second])
    assert store.get_by_document("document-1")
    assert store.replace_document([first, second]) == 2
    assert {record.embedding_id for record in store.get_by_document("document-1")} == {"embedding-1", "embedding-2"}


def test_json_migration_rejects_unknown_provenance_and_keeps_artifact(tmp_path):
    artifacts = LocalEmbeddingArtifactStore(tmp_path / "json")
    vectors = InMemoryVectorStore()
    artifacts.write("document-1", [replace(make_record(), model_revision=None)])

    class Chunks:
        def list_chunks(self, _document_id):
            from app.chunking.models import TextChunk

            chunk = TextChunk("chunk-1", "document-1", 0, 1, 1, 1, "kept in SQLite", 4, "source.txt")
            return "completed", [chunk]

    result = EmbeddingMigrationService(artifacts, Chunks(), vectors).migrate_document("document-1")

    assert result.imported_count == 0
    assert result.skipped_count == 1
    assert "revision" in result.issues[0].reason
    assert artifacts.read("document-1") is not None


def test_json_migration_is_repeatable_and_skips_missing_chunks(tmp_path):
    artifacts = LocalEmbeddingArtifactStore(tmp_path / "json")
    vectors = InMemoryVectorStore()
    records = [make_record(), make_record("embedding-2", chunk_id="removed-chunk")]
    artifacts.write("document-1", records)

    class Chunks:
        def list_chunks(self, _document_id):
            from app.chunking.models import TextChunk

            return "completed", [TextChunk("chunk-1", "document-1", 0, 1, 1, 1, "text", 4, "source.txt")]

    service = EmbeddingMigrationService(artifacts, Chunks(), vectors)
    first = service.migrate_document("document-1")
    second = service.migrate_document("document-1")

    assert first.imported_count == second.imported_count == 1
    assert first.skipped_count == second.skipped_count == 1
    assert vectors.count() == 1
    assert artifacts.read("document-1") == records
