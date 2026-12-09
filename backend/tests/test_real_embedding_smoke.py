import math
import os

import pytest

from app.chunking.models import TextChunk
from app.core.config import get_settings
from app.embeddings.exceptions import ChunksExceedModelLimit
from app.embeddings.service import EmbeddingService


@pytest.mark.skipif(
    os.getenv("RUN_REAL_EMBEDDING_TEST") != "1",
    reason="Set RUN_REAL_EMBEDDING_TEST=1 to load/download the configured model.",
)
def test_real_sentence_transformer_outputs_finite_384_dimensional_vector():
    chunk = TextChunk(
        chunk_id="smoke-chunk",
        document_id="12345678-1234-5678-1234-567812345678",
        chunk_index=0,
        page_number=None,
        page_start=None,
        page_end=None,
        text="A small deterministic embedding smoke test.",
        token_count=7,
        original_filename="smoke.txt",
    )
    settings = get_settings()
    service = EmbeddingService(
        model_name=settings.embedding_model_name,
        model_revision=settings.embedding_model_revision,
        device="cpu",
    )
    info = service.model_info()
    assert info.device == "cpu"

    record = service.embed_chunks([chunk])[0]
    repeated_record = service.embed_chunks([chunk])[0]
    vector_norm = math.sqrt(sum(value * value for value in record.vector))

    assert record.embedding_dimension == 384
    assert len(record.vector) == 384
    assert all(math.isfinite(value) for value in record.vector)
    assert info.max_seq_length == 256
    assert info.tokenizer_class.startswith("BertTokenizer")
    assert "Pooling" in info.module_types
    assert "mean_tokens" in info.pooling_modes
    assert info.has_normalize_module
    assert record.model_revision == settings.embedding_model_revision
    assert record.sentence_transformers_version
    assert record.transformers_version
    assert record.torch_version
    assert math.isclose(vector_norm, 1.0, rel_tol=1e-4, abs_tol=1e-4)
    assert repeated_record.embedding_id == record.embedding_id
    assert repeated_record.vector == pytest.approx(record.vector, abs=1e-6)

    over_limit_chunk = TextChunk(
        **{
            **chunk.__dict__,
            "chunk_id": "over-limit-chunk",
            "text": "word " * info.max_seq_length,
        }
    )
    with pytest.raises(ChunksExceedModelLimit, match="exceed the model's"):
        service.embed_chunks([over_limit_chunk])
