import os
import math

import pytest

from app.chunking.models import TextChunk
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
    service = EmbeddingService(
        model_name=os.getenv(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        ),
        device="cpu",
    )

    record = service.embed_chunks([chunk])[0]

    assert record.embedding_dimension == 384
    assert len(record.vector) == 384
    assert all(math.isfinite(value) for value in record.vector)
