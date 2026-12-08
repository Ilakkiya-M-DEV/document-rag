import json
import math
import sys
from types import SimpleNamespace

import pytest

from app.chunking.models import TextChunk
from app.embeddings.exceptions import (
    ChunksExceedModelLimit,
    EmbeddingInferenceError,
    InvalidEmbeddingInput,
    ModelUnavailable,
)
from app.embeddings.model_loader import clear_model_cache, load_sentence_model
from app.embeddings.model_loader import resolve_device
from app.embeddings.service import EmbeddingService
from app.embeddings.storage import LocalEmbeddingArtifactStore


class FakeTokenizer:
    def __call__(self, text, **kwargs):
        assert kwargs == {"add_special_tokens": True, "truncation": False}
        return {"input_ids": [101, *text.split(), 102]}


class FakeModel:
    tokenizer = FakeTokenizer()
    max_seq_length = 8
    device = "cpu"

    def __init__(self, dimension=3, error=None):
        self.dimension = dimension
        self.error = error
        self.calls = []

    def get_sentence_embedding_dimension(self):
        return self.dimension

    def encode(self, sentences, **kwargs):
        self.calls.append((sentences, kwargs))
        if self.error:
            raise self.error
        return [[float(len(text)), 0.25, -0.5] for text in sentences]


def _chunk(index: int = 0, text: str = "alpha beta") -> TextChunk:
    return TextChunk(
        chunk_id=f"chunk-{index}",
        document_id="12345678-1234-5678-1234-567812345678",
        chunk_index=index,
        page_number=2,
        page_start=2,
        page_end=3,
        text=text,
        token_count=2,
        original_filename="source.pdf",
    )


def _service(model: FakeModel, batch_size: int = 2) -> EmbeddingService:
    return EmbeddingService(
        model_name="test/model",
        device="cpu",
        batch_size=batch_size,
        model_loader=lambda _name, _device: model,
    )


def test_model_information_uses_reported_dimension_sequence_and_device():
    info = _service(FakeModel(dimension=7)).model_info()
    assert (info.embedding_dimension, info.max_seq_length, info.device) == (7, 8, "cpu")


def test_cpu_device_is_supported_without_gpu_detection():
    assert resolve_device("cpu") == "cpu"


def test_embedding_batch_preserves_chunk_and_page_metadata():
    model = FakeModel()
    records = _service(model).embed_chunks([_chunk()])

    assert len(records) == 1
    record = records[0]
    assert record.chunk_id == "chunk-0"
    assert record.document_id == _chunk().document_id
    assert record.chunk_index == 0
    assert (record.page_number, record.page_start, record.page_end) == (2, 2, 3)
    assert record.original_filename == "source.pdf"
    assert record.embedding_model == "test/model"
    assert record.embedding_dimension == 3
    assert record.max_seq_length == 8
    assert record.token_count == 4  # Two words plus model special tokens.
    assert record.vector == [10.0, 0.25, -0.5]
    assert math.isfinite(record.vector[0])


def test_multiple_chunks_are_encoded_in_a_configured_batch():
    model = FakeModel()
    service = _service(model, batch_size=7)

    records = service.embed_chunks([_chunk(0), _chunk(1, "three four")])

    assert len(records) == 2
    assert model.calls[0][1]["batch_size"] == 7
    assert model.calls[0][1]["show_progress_bar"] is False
    assert model.calls[0][1]["convert_to_numpy"] is True
    assert model.calls[0][1]["normalize_embeddings"] is False


@pytest.mark.parametrize("text", ["", " \n\t "])
def test_empty_text_is_rejected(text: str):
    with pytest.raises(InvalidEmbeddingInput):
        _service(FakeModel()).embed_chunks([_chunk(text=text)])


def test_duplicate_chunk_ids_are_rejected():
    with pytest.raises(InvalidEmbeddingInput, match="unique"):
        _service(FakeModel()).embed_chunks([_chunk(), _chunk()])


def test_over_limit_inputs_report_count_and_are_not_sent_to_encode():
    model = FakeModel()
    with pytest.raises(ChunksExceedModelLimit, match="1 of 1 chunks \(100.0%\)"):
        _service(model).embed_chunks([_chunk(text="one two three four five six seven")])
    assert model.calls == []


def test_wrong_dimension_is_reported_as_inference_failure():
    model = FakeModel(dimension=4)
    with pytest.raises(EmbeddingInferenceError, match="could not encode"):
        _service(model).embed_chunks([_chunk()])


def test_model_inference_errors_are_sanitized():
    model = FakeModel(error=RuntimeError("private runtime detail"))
    with pytest.raises(EmbeddingInferenceError) as error:
        _service(model).embed_chunks([_chunk()])
    assert "private runtime detail" not in error.value.detail


def test_loaded_model_is_reused(monkeypatch):
    calls = []
    fake_package = SimpleNamespace(
        SentenceTransformer=lambda model_name, device: calls.append((model_name, device)) or object()
    )
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_package)
    monkeypatch.setattr("app.embeddings.model_loader.resolve_device", lambda _device: "cpu")
    clear_model_cache()
    try:
        first = load_sentence_model("mock/model", "auto")
        second = load_sentence_model("mock/model", "auto")
    finally:
        clear_model_cache()

    assert first is second
    assert calls == [("mock/model", "cpu")]


def test_embedding_settings_are_environment_configurable(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("EMBEDDING_MODEL_NAME", "local/test-model")
    monkeypatch.setenv("EMBEDDING_DEVICE", "cpu")
    monkeypatch.setenv("EMBEDDING_BATCH_SIZE", "9")
    get_settings.cache_clear()
    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()

    assert settings.embedding_model_name == "local/test-model"
    assert settings.embedding_device == "cpu"
    assert settings.embedding_batch_size == 9


def test_model_initialization_errors_are_safe(monkeypatch):
    def fail(_name, _device):
        raise RuntimeError("internal download path")

    service = EmbeddingService("test/model", model_loader=fail)
    with pytest.raises(ModelUnavailable) as error:
        service.model_info()
    assert "internal download path" not in error.value.detail


def test_artifact_store_atomically_replaces_and_reads_records(tmp_path):
    store = LocalEmbeddingArtifactStore(tmp_path / "embeddings")
    model = FakeModel()
    record = _service(model).embed_chunks([_chunk()])[0]

    store.write(record.document_id, [record])
    first_payload = json.loads(next((tmp_path / "embeddings").glob("*.json")).read_text())
    store.write(record.document_id, [record])

    assert first_payload["format_version"] == 1
    assert store.read(record.document_id) == [record]
    assert len(list((tmp_path / "embeddings").glob("*.json"))) == 1
    assert not list((tmp_path / "embeddings").glob("*.tmp"))
