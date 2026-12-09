import logging
from functools import lru_cache
from threading import Lock
from typing import Protocol

logger = logging.getLogger(__name__)
_MODEL_LOAD_LOCK = Lock()


class SentenceModel(Protocol):
    tokenizer: object
    max_seq_length: int | None

    def get_sentence_embedding_dimension(self) -> int | None: ...

    def encode(self, sentences: list[str], **kwargs: object) -> object: ...


def resolve_device(preference: str) -> str:
    if preference in {"cpu", "cuda"}:
        return preference
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except (ImportError, OSError, RuntimeError):
        logger.info("embedding_device_detection_unavailable", extra={"device": "cpu"})
        return "cpu"


def load_sentence_model(
    model_name: str, revision: str, device_preference: str
) -> SentenceModel:
    device = resolve_device(device_preference)
    with _MODEL_LOAD_LOCK:
        return _load_cached_model(model_name, revision, device)


@lru_cache(maxsize=4)
def _load_cached_model(model_name: str, revision: str, device: str) -> SentenceModel:
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(model_name, revision=revision, device=device)
    except Exception as error:
        logger.error(
            "embedding_model_initialization_failed",
            extra={"event": "embeddings.model_initialization_failed", "error_type": type(error).__name__},
        )
        from app.embeddings.exceptions import ModelUnavailable

        raise ModelUnavailable(
            "The embedding model could not be loaded. Check model download access and runtime installation."
        ) from error


def clear_model_cache() -> None:
    with _MODEL_LOAD_LOCK:
        _load_cached_model.cache_clear()
