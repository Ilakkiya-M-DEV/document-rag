from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import (
    get_embedding_artifact_store,
    get_embedding_generation_service,
    get_retrieval_service,
    get_vector_store,
)
from app.api.dependencies import get_chunking_service
from app.embeddings.generation_service import EmbeddingGenerationService
from app.embeddings.service import EmbeddingService
from app.embeddings.storage import LocalEmbeddingArtifactStore
from app.ingestion.exceptions import DocumentStorageError
from app.main import app
from app.retrieval.service import RetrievalService


class ApiTokenizer:
    def __call__(self, text, **_kwargs):
        return {"input_ids": [101, *text.split(), 102]}


class ApiModel:
    tokenizer = ApiTokenizer()
    max_seq_length = 20
    device = "cpu"

    def get_sentence_embedding_dimension(self):
        return 12

    def encode(self, texts, **_kwargs):
        return [[float(index + value) for value in range(12)] for index, _ in enumerate(texts)]


@pytest.fixture
def embedding_client(api_client: TestClient, document_service, tmp_path):
    chunks = app.dependency_overrides[get_chunking_service]()
    artifact_store = LocalEmbeddingArtifactStore(tmp_path / "isolated-embedding-artifacts")
    vectors = app.dependency_overrides[get_vector_store]()
    service = EmbeddingGenerationService(
        documents=document_service,
        chunks=chunks,
        embeddings=EmbeddingService(
            model_name="test/model",
            model_revision="a" * 40,
            device="cpu",
            batch_size=4,
            model_loader=lambda _name, _revision, _device: ApiModel(),
        ),
        vector_store=vectors,
    )
    app.dependency_overrides[get_embedding_generation_service] = lambda: service
    app.dependency_overrides[get_retrieval_service] = lambda: RetrievalService(
        documents=document_service,
        chunks=chunks,
        embeddings=service.embeddings,
        vector_store=vectors,
        default_top_k=5,
    )
    app.dependency_overrides[get_embedding_artifact_store] = lambda: artifact_store
    yield api_client
    app.dependency_overrides.pop(get_embedding_generation_service, None)
    app.dependency_overrides.pop(get_retrieval_service, None)
    app.dependency_overrides.pop(get_embedding_artifact_store, None)


def test_embedding_generation_and_inspection_preserve_traceability(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("embedding.txt", b"alpha beta gamma delta epsilon", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")

    generated = embedding_client.post(f"/api/documents/{document_id}/embeddings")
    first_inspection = embedding_client.get(f"/api/documents/{document_id}/embeddings")
    repeated = embedding_client.post(f"/api/documents/{document_id}/embeddings")
    inspected = embedding_client.get(f"/api/documents/{document_id}/embeddings")

    assert generated.status_code == 200
    assert generated.json()["document_id"] == document_id
    assert generated.json()["chunks_processed"] == generated.json()["embedding_count"]
    assert generated.json()["embedding_model"] == "test/model"
    assert generated.json()["model_revision"] == "a" * 40
    assert generated.json()["embedding_dimension"] == 12
    assert generated.json()["max_seq_length"] == 20
    assert generated.json()["truncated_chunk_count"] == 0
    assert generated.json()["vector_storage_status"] == "ready"
    assert generated.json()["collection_name"].startswith("test_")
    assert generated.json()["stored_embedding_count"] == generated.json()["embedding_count"]
    assert repeated.json() == generated.json()
    assert inspected.status_code == 200
    assert [item["embedding_id"] for item in inspected.json()["embeddings"]] == [
        item["embedding_id"] for item in first_inspection.json()["embeddings"]
    ]
    metadata = inspected.json()["embeddings"][0]
    assert metadata["original_filename"] == "embedding.txt"
    assert metadata["document_id"] == document_id
    assert metadata["chunk_index"] == 0
    assert "vector" not in metadata

    detail = embedding_client.get(
        f"/api/documents/{document_id}/embeddings/{metadata['embedding_id']}"
    )
    assert detail.status_code == 200
    assert detail.json()["vector_dimension"] == 12
    assert detail.json()["chunk_text"]
    assert len(detail.json()["vector_preview"]) == 8
    storage = embedding_client.get("/api/embeddings/storage")
    assert storage.status_code == 200
    assert storage.json()["total_embedding_count"] == generated.json()["embedding_count"]

    embedding_client.post(f"/api/documents/{document_id}/chunk")
    assert embedding_client.get(
        f"/api/documents/{document_id}/embeddings"
    ).json()["summary"]["processing_status"] == "not_started"


def test_embedding_generation_requires_chunks(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("not-chunked.txt", b"alpha beta", "text/plain")},
    ).json()

    response = embedding_client.post(
        f"/api/documents/{upload['document_id']}/embeddings"
    )

    assert response.status_code == 409
    assert "Generate document chunks" in response.json()["detail"]


def test_inspection_reports_missing_vector_records_and_generation_persists_to_chroma_adapter(
    embedding_client,
):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("recover.txt", b"alpha beta", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    generation = app.dependency_overrides[get_embedding_generation_service]()

    missing = embedding_client.get(f"/api/documents/{document_id}/embeddings")
    assert missing.status_code == 200
    assert missing.json()["summary"]["processing_status"] == "not_started"

    embedding_client.post(f"/api/documents/{document_id}/embeddings")
    assert app.dependency_overrides[get_embedding_artifact_store]().read(document_id) is None
    assert generation.vector_store.count() == 1


def test_json_migration_imports_repeatably_and_retains_source_artifact(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("migration.txt", b"alpha beta gamma", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    generation = app.dependency_overrides[get_embedding_generation_service]()
    _, chunks = generation.chunks.list_chunks(document_id)
    records = generation.embeddings.embed_chunks(chunks)
    artifacts = app.dependency_overrides[get_embedding_artifact_store]()
    artifacts.write(document_id, records)

    first = embedding_client.post(f"/api/documents/{document_id}/embeddings/migrate")
    second = embedding_client.post(f"/api/documents/{document_id}/embeddings/migrate")
    inspection = embedding_client.get(f"/api/documents/{document_id}/embeddings")

    assert first.status_code == second.status_code == 200
    assert first.json()["imported_count"] == second.json()["imported_count"] == len(records)
    assert first.json()["skipped_count"] == first.json()["failed_count"] == 0
    assert artifacts.read(document_id) == records
    assert inspection.json()["storage"]["status"] == "ready"
    assert inspection.json()["storage"]["stored_embedding_count"] == len(records)


def test_json_migration_reports_missing_provenance_as_skipped(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("legacy.txt", b"alpha beta", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    generation = app.dependency_overrides[get_embedding_generation_service]()
    _, chunks = generation.chunks.list_chunks(document_id)
    record = replace(generation.embeddings.embed_chunks(chunks)[0], model_revision=None)
    app.dependency_overrides[get_embedding_artifact_store]().write(document_id, [record])

    response = embedding_client.post(f"/api/documents/{document_id}/embeddings/migrate")

    assert response.status_code == 200
    assert response.json()["imported_count"] == 0
    assert response.json()["skipped_count"] == 1
    assert "revision" in response.json()["issues"][0]["reason"]
    assert app.dependency_overrides[get_embedding_artifact_store]().read(document_id) == [record]


def test_embedding_endpoint_rejects_over_limit_chunks_without_artifacts(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("large.txt", b"one two three four five six seven eight nine", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    service = app.dependency_overrides[get_embedding_generation_service]()
    service.embeddings.model_loader = lambda _name, _revision, _device: type(
        "ShortSequenceModel",
        (ApiModel,),
        {"max_seq_length": 5},
    )()

    response = embedding_client.post(f"/api/documents/{document_id}/embeddings")
    inspection = embedding_client.get(f"/api/documents/{document_id}/embeddings")

    assert response.status_code == 422
    assert "chunks" in response.json()["detail"]
    assert inspection.json()["summary"]["processing_status"] == "not_started"
    assert inspection.json()["embeddings"] == []


def test_embedding_api_returns_not_found_for_missing_documents(embedding_client):
    assert embedding_client.post("/api/documents/missing/embeddings").status_code == 404
    assert embedding_client.get("/api/documents/missing/embeddings").status_code == 404


def test_failed_document_delete_restores_vector_records(
    embedding_client, document_service, monkeypatch
):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("delete.txt", b"alpha beta", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    embedding_client.post(f"/api/documents/{document_id}/embeddings")

    def fail_delete(_document_id):
        raise DocumentStorageError("Document metadata could not be deleted.")

    monkeypatch.setattr(document_service, "delete_document", fail_delete)
    response = embedding_client.delete(f"/api/documents/{document_id}")

    assert response.status_code == 500
    inspection = embedding_client.get(f"/api/documents/{document_id}/embeddings")
    assert inspection.status_code == 200
    assert inspection.json()["summary"]["processing_status"] == "completed"
    assert inspection.json()["embeddings"]


def test_inspection_removes_vector_records_that_no_longer_match_saved_chunks(
    embedding_client,
):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("stale.txt", b"alpha beta", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    embedding_client.post(f"/api/documents/{document_id}/embeddings")
    generation = app.dependency_overrides[get_embedding_generation_service]()
    records = generation.vector_store.get_by_document(document_id)
    assert records
    generation.vector_store.replace_document(
        [replace(records[0], chunk_id="stale-chunk-id")],
    )

    response = embedding_client.get(f"/api/documents/{document_id}/embeddings")

    assert response.status_code == 200
    assert response.json()["summary"]["processing_status"] == "not_started"
    assert response.json()["embeddings"] == []
    assert generation.vector_store.get_by_document(document_id) == []


def test_document_search_returns_ranked_sqlite_passages_and_provenance(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("security.txt", b"security training happens annually. incidents need quick reporting.", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    embedding_client.post(f"/api/documents/{document_id}/embeddings")

    response = embedding_client.post(
        f"/api/documents/{document_id}/search",
        json={"query": "  How often should training happen?  ", "top_k": 1},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["query"] == "  How often should training happen?  "
    assert result["document_filename"] == "security.txt"
    assert result["embedding_model"] == "test/model"
    assert result["model_revision"] == "a" * 40
    assert result["collection_name"].startswith("test_")
    assert result["distance_metric"] == "cosine"
    assert result["requested_top_k"] == 1
    assert result["result_count"] == 1
    assert result["stale_references_skipped"] == 0
    assert result["results"][0]["text"]
    assert result["results"][0]["document_id"] == document_id
    assert result["results"][0]["original_filename"] == "security.txt"
    assert result["results"][0]["chunk_id"]
    assert isinstance(result["results"][0]["distance"], float)


def test_document_search_reports_missing_or_invalid_inputs(embedding_client):
    assert embedding_client.post(
        "/api/documents/missing/search", json={"query": "question"}
    ).status_code == 404

    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("no-vectors.txt", b"plain source text", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    assert embedding_client.post(
        f"/api/documents/{document_id}/search", json={"query": "question"}
    ).status_code == 409
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    assert embedding_client.post(
        f"/api/documents/{document_id}/search", json={"query": "question"}
    ).status_code == 409
    assert embedding_client.post(
        f"/api/documents/{document_id}/search", json={"query": "  "}
    ).status_code == 422
    assert embedding_client.post(
        f"/api/documents/{document_id}/search", json={"query": "question", "top_k": 21}
    ).status_code == 422
    assert embedding_client.post(
        f"/api/documents/{document_id}/search", json={"query": "x" * 2_001}
    ).status_code == 422


def test_document_search_uses_only_the_matching_embedding_space(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("mismatch.txt", b"plain source text", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    embedding_client.post(f"/api/documents/{document_id}/embeddings")
    original = app.dependency_overrides[get_retrieval_service]()
    app.dependency_overrides[get_retrieval_service] = lambda: RetrievalService(
        documents=original.documents,
        chunks=original.chunks,
        embeddings=EmbeddingService(
            model_name="another/model",
            model_revision="a" * 40,
            device="cpu",
            model_loader=lambda _name, _revision, _device: ApiModel(),
        ),
        vector_store=original.vector_store,
    )

    response = embedding_client.post(
        f"/api/documents/{document_id}/search", json={"query": "question"}
    )

    assert response.status_code == 409
    assert "does not match" in response.json()["detail"]


def test_document_search_exposes_stale_vector_diagnostics(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("stale-search.txt", b"plain source text", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    embedding_client.post(f"/api/documents/{document_id}/embeddings")
    service = app.dependency_overrides[get_embedding_generation_service]()
    record = service.vector_store.get_by_document(document_id)[0]
    service.vector_store.replace_document([replace(record, chunk_id="missing-chunk")])

    response = embedding_client.post(
        f"/api/documents/{document_id}/search", json={"query": "question"}
    )

    assert response.status_code == 200
    assert response.json()["results"] == []
    assert response.json()["result_count"] == 0
    assert response.json()["stale_references_skipped"] == 1
