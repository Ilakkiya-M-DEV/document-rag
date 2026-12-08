import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import (
    get_embedding_artifact_store,
    get_embedding_generation_service,
)
from app.api.dependencies import get_chunking_service
from app.embeddings.generation_service import EmbeddingGenerationService
from app.embeddings.service import EmbeddingService
from app.embeddings.storage import LocalEmbeddingArtifactStore
from app.main import app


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
    service = EmbeddingGenerationService(
        documents=document_service,
        chunks=chunks,
        embeddings=EmbeddingService(
            model_name="test/model",
            device="cpu",
            batch_size=4,
            model_loader=lambda _name, _device: ApiModel(),
        ),
        artifact_store=artifact_store,
    )
    app.dependency_overrides[get_embedding_generation_service] = lambda: service
    app.dependency_overrides[get_embedding_artifact_store] = lambda: artifact_store
    yield api_client
    app.dependency_overrides.pop(get_embedding_generation_service, None)
    app.dependency_overrides.pop(get_embedding_artifact_store, None)


def test_embedding_generation_and_inspection_preserve_traceability(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("embedding.txt", b"alpha beta gamma delta epsilon", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")

    generated = embedding_client.post(f"/api/documents/{document_id}/embeddings")
    repeated = embedding_client.post(f"/api/documents/{document_id}/embeddings")
    inspected = embedding_client.get(f"/api/documents/{document_id}/embeddings")

    assert generated.status_code == 200
    assert generated.json()["document_id"] == document_id
    assert generated.json()["chunks_processed"] == generated.json()["embedding_count"]
    assert generated.json()["embedding_model"] == "test/model"
    assert generated.json()["embedding_dimension"] == 12
    assert generated.json()["max_seq_length"] == 20
    assert generated.json()["truncated_chunk_count"] == 0
    assert repeated.json() == generated.json()
    assert inspected.status_code == 200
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


def test_embedding_endpoint_rejects_over_limit_chunks_without_artifacts(embedding_client):
    upload = embedding_client.post(
        "/api/documents/upload",
        files={"file": ("large.txt", b"one two three four five six seven eight nine", "text/plain")},
    ).json()
    document_id = upload["document_id"]
    embedding_client.post(f"/api/documents/{document_id}/chunk")
    service = app.dependency_overrides[get_embedding_generation_service]()
    service.embeddings.model_loader = lambda _name, _device: type(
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
