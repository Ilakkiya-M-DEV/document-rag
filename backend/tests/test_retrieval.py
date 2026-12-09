from dataclasses import replace
from types import SimpleNamespace

import pytest

from app.chunking.models import TextChunk
from app.embeddings.exceptions import InvalidEmbeddingInput
from app.embeddings.models import EmbeddingRecord
from app.embeddings.service import EmbeddingService
from app.ingestion.exceptions import DocumentNotFound
from app.retrieval.exceptions import IncompatibleEmbeddingSpace, RetrievalNotReady
from app.retrieval.service import RetrievalService
from app.vector_store.exceptions import VectorStoreError
from tests.fakes import InMemoryVectorStore


class QueryTokenizer:
    def __call__(self, text, **_kwargs):
        return {"input_ids": [101, *text.split(), 102]}


class QueryModel:
    tokenizer = QueryTokenizer()
    max_seq_length = 16
    device = "cpu"

    def __init__(self, vector=None):
        self.vector = vector or [1.0, 0.0, 0.0]

    def get_sentence_embedding_dimension(self):
        return 3

    def encode(self, texts, **_kwargs):
        return [self.vector for _ in texts]


def setup_service(records=None, chunk_ids=("chunk-close", "chunk-far"), model_name="test/model"):
    document = SimpleNamespace(
        document_id="document-1", original_filename="source.pdf"
    )
    chunks = [
        TextChunk(
            chunk_id=chunk_id, document_id="document-1", chunk_index=index,
            page_number=index + 1, page_start=index + 1, page_end=index + 1,
            text=f"Authoritative source passage {index}.", token_count=4,
            original_filename="source.pdf",
        )
        for index, chunk_id in enumerate(chunk_ids)
    ]

    class Documents:
        def get_document(self, document_id):
            if document_id != document.document_id:
                raise DocumentNotFound("Document not found.")
            return document

    class Chunks:
        def list_chunks(self, document_id):
            if document_id != document.document_id:
                raise DocumentNotFound("Document not found.")
            return ("completed" if chunks else "not_started"), chunks

    model = QueryModel()
    embedding_service = EmbeddingService(
        model_name=model_name,
        model_revision="a" * 40,
        device="cpu",
        model_loader=lambda _name, _revision, _device: model,
    )
    info = embedding_service.model_info()
    saved = records if records is not None else [
        EmbeddingRecord(
            embedding_id=f"embedding-{index}", chunk_id=chunk_id,
            document_id="document-1", chunk_index=index, page_number=index + 1,
            page_start=index + 1, page_end=index + 1, original_filename="source.pdf",
            embedding_model=info.model_name, model_revision=info.model_revision,
            embedding_dimension=info.embedding_dimension, max_seq_length=info.max_seq_length,
            token_count=4, vector=vector, generated_at="2026-12-09T00:00:00+00:00",
            sentence_transformers_version=info.sentence_transformers_version,
            transformers_version=info.transformers_version, torch_version=info.torch_version,
        )
        for index, (chunk_id, vector) in enumerate(
            zip(chunk_ids, ([1.0, 0.0, 0.0], [0.0, 1.0, 0.0]), strict=True)
        )
    ]
    vectors = InMemoryVectorStore()
    vectors.upsert_records(saved)
    return RetrievalService(Documents(), Chunks(), embedding_service, vectors), vectors


def test_retrieval_preserves_rank_and_resolves_authoritative_sqlite_text():
    service, _vectors = setup_service()

    result = service.search("document-1", "Which passage is closest?", top_k=2)

    assert [item.chunk_id for item in result.results] == ["chunk-close", "chunk-far"]
    assert [item.text for item in result.results] == [
        "Authoritative source passage 0.", "Authoritative source passage 1."
    ]
    assert result.results[0].distance == pytest.approx(0)
    assert result.results[1].distance == pytest.approx(1)
    assert result.distance_metric == "cosine"
    assert result.collection_name.startswith("test_")
    assert result.result_count == 2


def test_retrieval_skips_stale_chunk_references_and_counts_them():
    service, vectors = setup_service()
    stored = vectors.get_by_document("document-1")
    vectors.replace_document([replace(stored[0], chunk_id="removed-chunk")])

    result = service.search("document-1", "question")

    assert result.results == ()
    assert result.stale_references_skipped == 1


def test_retrieval_requires_saved_vectors_and_a_matching_embedding_space():
    service, vectors = setup_service()
    vectors.delete_document("document-1")
    with pytest.raises(RetrievalNotReady, match="Generate embeddings"):
        service.search("document-1", "question")

    service, _vectors = setup_service()
    service.embeddings.model_name = "different/model"
    with pytest.raises(IncompatibleEmbeddingSpace, match="does not match"):
        service.search("document-1", "question")


def test_retrieval_rejects_multiple_stored_embedding_spaces():
    service, vectors = setup_service()
    original = vectors.get_by_document("document-1")[0]
    vectors.upsert_records([
        replace(original, embedding_id="other-revision", model_revision="b" * 40)
    ])

    with pytest.raises(IncompatibleEmbeddingSpace, match="multiple embedding configurations"):
        service.search("document-1", "question")


@pytest.mark.parametrize("query,top_k", [("  ", 1), ("question", 0), ("question", 21)])
def test_retrieval_validates_query_and_top_k(query, top_k):
    service, _vectors = setup_service()
    with pytest.raises(InvalidEmbeddingInput):
        service.search("document-1", query, top_k)


def test_retrieval_reports_vector_store_errors_without_returning_passages():
    service, vectors = setup_service()

    def fail_search(*_args, **_kwargs):
        raise VectorStoreError("The compatible vector collection could not be searched.")

    vectors.search = fail_search
    with pytest.raises(VectorStoreError, match="could not be searched"):
        service.search("document-1", "question")
