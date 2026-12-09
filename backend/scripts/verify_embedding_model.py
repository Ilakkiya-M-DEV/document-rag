"""Verify the configured embedding model on CPU and print runtime details."""

import json
import math

from app.chunking.models import TextChunk
from app.core.config import get_settings
from app.embeddings.exceptions import ChunksExceedModelLimit
from app.embeddings.service import EmbeddingService


def main() -> None:
    settings = get_settings()
    service = EmbeddingService(
        model_name=settings.embedding_model_name,
        model_revision=settings.embedding_model_revision,
        device="cpu",
        batch_size=settings.embedding_batch_size,
    )
    model_info = service.model_info()
    chunk = TextChunk(
        chunk_id="phase-04-1-verification",
        document_id="12345678-1234-5678-1234-567812345678",
        chunk_index=0,
        page_number=None,
        page_start=None,
        page_end=None,
        text="A repeatable CPU embedding verification sample.",
        token_count=6,
        original_filename="verification.txt",
    )
    first = service.embed_chunks([chunk])[0]
    second = service.embed_chunks([chunk])[0]
    vector_norm = math.sqrt(sum(value * value for value in first.vector))
    over_limit_chunk = TextChunk(
        chunk_id="phase-04-1-over-limit",
        document_id=chunk.document_id,
        chunk_index=1,
        page_number=None,
        page_start=None,
        page_end=None,
        text="word " * model_info.max_seq_length,
        token_count=model_info.max_seq_length,
        original_filename=chunk.original_filename,
    )
    try:
        service.embed_chunks([over_limit_chunk])
    except ChunksExceedModelLimit as error:
        over_limit_rejected = True
        over_limit_detail = error.detail
    else:
        over_limit_rejected = False
        over_limit_detail = None

    report = {
        "model_name": model_info.model_name,
        "model_revision": model_info.model_revision,
        "sentence_transformers_version": model_info.sentence_transformers_version,
        "transformers_version": model_info.transformers_version,
        "torch_version": model_info.torch_version,
        "device": model_info.device,
        "tokenizer_class": model_info.tokenizer_class,
        "maximum_sequence_length": model_info.max_seq_length,
        "embedding_dimension": model_info.embedding_dimension,
        "module_types": model_info.module_types,
        "pooling_modes": model_info.pooling_modes,
        "has_normalize_module": model_info.has_normalize_module,
        "encode_normalize_embeddings": False,
        "vector_finite": all(math.isfinite(value) for value in first.vector),
        "vector_l2_norm": vector_norm,
        "expected_configuration_matches": (
            model_info.embedding_dimension == 384
            and model_info.max_seq_length == 256
            and model_info.tokenizer_class.startswith("BertTokenizer")
            and "mean_tokens" in model_info.pooling_modes
            and model_info.has_normalize_module
        ),
        "repeat_generation_same_id": first.embedding_id == second.embedding_id,
        "repeat_generation_same_values": all(
            abs(left - right) <= 1e-6
            for left, right in zip(first.vector, second.vector, strict=True)
        ),
        "over_limit_chunk_rejected": over_limit_rejected,
        "over_limit_detail": over_limit_detail,
    }
    print(json.dumps(report, indent=2))
    if (
        not report["vector_finite"]
        or not report["repeat_generation_same_values"]
        or not report["repeat_generation_same_id"]
    ):
        raise SystemExit("Model verification failed: invalid or unstable vectors.")
    if not report["expected_configuration_matches"]:
        raise SystemExit("Model verification failed: runtime configuration differs from the pinned model expectation.")
    if not math.isclose(vector_norm, 1.0, rel_tol=1e-4, abs_tol=1e-4):
        raise SystemExit("Model verification failed: vector norm is not approximately one.")
    if not over_limit_rejected:
        raise SystemExit("Model verification failed: over-limit input was not rejected.")


if __name__ == "__main__":
    main()
