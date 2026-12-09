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
from app.embeddings.exceptions import EmbeddingStorageError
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
        model_revision="a" * 40,
        device="cpu",
        batch_size=batch_size,
        model_loader=lambda _name, _revision, _device: model,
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
    assert record.model_revision == "a" * 40


def test_query_embedding_reuses_configured_model_and_validates_output():
    model = FakeModel()
    vector, info = _service(model).embed_query("alpha beta")

    assert vector == [10.0, 0.25, -0.5]
    assert info.model_name == "test/model"
    assert info.model_revision == "a" * 40
    assert model.calls[-1][0] == ["alpha beta"]
    assert model.calls[-1][1]["normalize_embeddings"] is False


@pytest.mark.parametrize("query", ["", "  \n "])
def test_query_embedding_rejects_blank_or_over_limit_input(query: str):
    with pytest.raises(InvalidEmbeddingInput):
        _service(FakeModel()).embed_query(query)


def test_query_embedding_rejects_non_finite_or_wrong_dimension_output():
    class InvalidModel(FakeModel):
        def encode(self, _sentences, **_kwargs):
            return [[float("inf"), 0.0, 0.0]]

    with pytest.raises(EmbeddingInferenceError, match="could not embed"):
        _service(InvalidModel()).embed_query("alpha")

    with pytest.raises(EmbeddingInferenceError, match="could not embed"):
        EmbeddingService(
            model_name="test/model", model_revision="a" * 40, device="cpu",
            model_loader=lambda _name, _revision, _device: FakeModel(dimension=4),
        ).embed_query("alpha")


def test_embedding_identity_changes_with_model_revision():
    chunk = _chunk()
    first = _service(FakeModel()).embed_chunks([chunk])[0]
    second = EmbeddingService(
        model_name="test/model",
        model_revision="b" * 40,
        device="cpu",
        model_loader=lambda _name, _revision, _device: FakeModel(),
    ).embed_chunks([chunk])[0]

    assert first.embedding_id != second.embedding_id


def test_embedding_identity_changes_with_library_versions(monkeypatch):
    monkeypatch.setattr(
        "app.embeddings.service._package_version", lambda _name: "1.0.0"
    )
    first = _service(FakeModel()).embed_chunks([_chunk()])[0]
    monkeypatch.setattr(
        "app.embeddings.service._package_version", lambda _name: "2.0.0"
    )
    second = _service(FakeModel()).embed_chunks([_chunk()])[0]

    assert first.embedding_id != second.embedding_id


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
        SentenceTransformer=lambda model_name, revision, device: calls.append(
            (model_name, revision, device)
        ) or object()
    )
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_package)
    monkeypatch.setattr("app.embeddings.model_loader.resolve_device", lambda _device: "cpu")
    clear_model_cache()
    try:
        first = load_sentence_model("mock/model", "a" * 40, "auto")
        second = load_sentence_model("mock/model", "a" * 40, "auto")
    finally:
        clear_model_cache()

    assert first is second
    assert calls == [("mock/model", "a" * 40, "cpu")]


def test_embedding_settings_are_environment_configurable(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("EMBEDDING_MODEL_NAME", "local/test-model")
    monkeypatch.setenv("EMBEDDING_MODEL_REVISION", "b" * 40)
    monkeypatch.setenv("EMBEDDING_DEVICE", "cpu")
    monkeypatch.setenv("EMBEDDING_BATCH_SIZE", "9")
    get_settings.cache_clear()
    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()
    assert settings.embedding_model_name == "local/test-model"
    assert settings.embedding_model_revision == "b" * 40
    assert settings.embedding_device == "cpu"
    assert settings.embedding_batch_size == 9


def test_retrieval_default_top_k_is_configurable_and_bounded(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("RETRIEVAL_DEFAULT_TOP_K", "9")
    get_settings.cache_clear()
    try:
        assert get_settings().retrieval_default_top_k == 9
        monkeypatch.setenv("RETRIEVAL_DEFAULT_TOP_K", "21")
        get_settings.cache_clear()
        with pytest.raises(ValueError, match="RETRIEVAL_DEFAULT_TOP_K"):
            get_settings()
    finally:
        get_settings.cache_clear()

def test_embedding_revision_requires_a_commit_sha(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("EMBEDDING_MODEL_REVISION", "main")
    get_settings.cache_clear()
    try:
        with pytest.raises(ValueError, match="40-character commit SHA"):
            get_settings()
    finally:
        get_settings.cache_clear()


def test_chroma_configuration_is_environment_driven_and_validated(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("CHROMA_PERSIST_DIRECTORY", "./temporary-vectors")
    monkeypatch.setenv("CHROMA_COLLECTION_PREFIX", "test_vectors")
    monkeypatch.setenv("CHROMA_DISTANCE_METRIC", "l2")
    get_settings.cache_clear()
    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()

    assert settings.chroma_persist_directory.name == "temporary-vectors"
    assert settings.chroma_collection_prefix == "test_vectors"
    assert settings.chroma_distance_metric == "l2"


@pytest.mark.parametrize(
    ("name", "value"),
    [("CHROMA_DISTANCE_METRIC", "manhattan"), ("CHROMA_COLLECTION_PREFIX", "bad prefix")],
)
def test_invalid_chroma_configuration_is_rejected(monkeypatch, name, value):
    from app.core.config import get_settings

    monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    try:
        with pytest.raises(ValueError, match="CHROMA"):
            get_settings()
    finally:
        get_settings.cache_clear()


def test_model_initialization_errors_are_safe():
    def fail(_name, _revision, _device):
        raise RuntimeError("internal download path")

    service = EmbeddingService("test/model", "a" * 40, model_loader=fail)
    with pytest.raises(ModelUnavailable) as error:
        service.model_info()
    assert "internal download path" not in error.value.detail


def test_artifact_store_atomically_replaces_and_reads_records(tmp_path):
    store = LocalEmbeddingArtifactStore(tmp_path / "embeddings")
    model = FakeModel()
    record = _service(model).embed_chunks([_chunk()])[0]

    store.write(record.document_id, [record])
    first_payload = json.loads(next((tmp_path / "embeddings").glob("*.json")).read_text())
    assert first_payload["format_version"] == 2
    store.write(record.document_id, [record])

    assert first_payload["format_version"] == 2
    assert store.read(record.document_id) == [record]
    assert len(list((tmp_path / "embeddings").glob("*.json"))) == 1
    assert not list((tmp_path / "embeddings").glob("*.tmp"))


def test_artifact_store_reads_phase04_records_as_untracked(tmp_path):
    store = LocalEmbeddingArtifactStore(tmp_path / "embeddings")
    record = _service(FakeModel()).embed_chunks([_chunk()])[0]
    legacy_record = json.loads(json.dumps(record.__dict__))
    legacy_record.pop("model_revision")
    legacy_record.pop("sentence_transformers_version")
    legacy_record.pop("transformers_version")
    directory = tmp_path / "embeddings"
    directory.mkdir()
    (directory / f"{record.document_id}.json").write_text(json.dumps({
        "format_version": 1,
        "document_id": record.document_id,
        "records": [legacy_record],
    }))

    recovered = store.read(record.document_id)

    assert recovered is not None
    assert recovered[0].model_revision is None
    assert recovered[0].sentence_transformers_version is None


def test_version2_artifact_requires_provenance_fields(tmp_path):
    store = LocalEmbeddingArtifactStore(tmp_path / "embeddings")
    record = _service(FakeModel()).embed_chunks([_chunk()])[0]
    raw_record = json.loads(json.dumps(record.__dict__))
    raw_record.pop("model_revision")
    directory = tmp_path / "embeddings"
    directory.mkdir()
    (directory / f"{record.document_id}.json").write_text(json.dumps({
        "format_version": 2,
        "document_id": record.document_id,
        "records": [raw_record],
    }))

    with pytest.raises(EmbeddingStorageError, match="Regenerate embeddings"):
        store.read(record.document_id)


def test_corrupt_artifact_can_be_replaced_by_regeneration(tmp_path):
    store = LocalEmbeddingArtifactStore(tmp_path / "embeddings")
    record = _service(FakeModel()).embed_chunks([_chunk()])[0]
    store.write(record.document_id, [record])
    artifact_path = next((tmp_path / "embeddings").glob("*.json"))
    artifact_path.write_text("not json")

    with pytest.raises(EmbeddingStorageError, match="Regenerate embeddings"):
        store.read(record.document_id)

    store.write(record.document_id, [record])
    assert store.read(record.document_id) == [record]


def test_failed_atomic_replace_keeps_previous_artifact_and_cleans_temp(
    tmp_path, monkeypatch
):
    store = LocalEmbeddingArtifactStore(tmp_path / "embeddings")
    record = _service(FakeModel()).embed_chunks([_chunk()])[0]
    store.write(record.document_id, [record])
    previous = store.read(record.document_id)
    def fail_replace(*_args):
        raise OSError("blocked")

    monkeypatch.setattr("app.embeddings.storage.os.replace", fail_replace)

    with pytest.raises(EmbeddingStorageError):
        store.write(record.document_id, [record])

    assert store.read(record.document_id) == previous
    assert not list((tmp_path / "embeddings").glob("*.tmp"))
