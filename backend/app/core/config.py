import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")
DEFAULT_EMBEDDING_MODEL_REVISION = "5641a7880f40ebf4035d05e60c5f9b7a9c272c84"
MAX_RETRIEVAL_TOP_K = 20
MAX_RETRIEVAL_QUERY_LENGTH = 2_000
BACKEND_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    """Runtime settings with local development defaults."""

    app_title: str
    app_version: str
    log_level: str
    cors_allowed_origins: tuple[str, ...]
    document_storage_dir: Path
    document_database_path: Path
    max_upload_size_bytes: int
    chunk_size_tokens: int
    chunk_overlap_tokens: int
    embedding_model_name: str
    embedding_model_revision: str
    embedding_device: str
    embedding_batch_size: int
    embedding_storage_dir: Path
    chroma_persist_directory: Path
    chroma_collection_prefix: str
    chroma_distance_metric: str
    retrieval_default_top_k: int


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Read supported settings from the process environment."""
    origins_value = os.getenv("CORS_ALLOWED_ORIGINS")
    if origins_value is None:
        origins = DEFAULT_CORS_ORIGINS
    else:
        origins = tuple(
            origin.strip()
            for origin in origins_value.split(",")
            if origin.strip()
        )

    max_upload_size_mb = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
    if max_upload_size_mb < 1:
        raise ValueError("MAX_UPLOAD_SIZE_MB must be at least 1.")

    chunk_size_tokens = int(os.getenv("CHUNK_SIZE_TOKENS", "200"))
    chunk_overlap_tokens = int(os.getenv("CHUNK_OVERLAP_TOKENS", "40"))
    if chunk_size_tokens < 1:
        raise ValueError("CHUNK_SIZE_TOKENS must be positive.")
    if chunk_overlap_tokens < 0 or chunk_overlap_tokens >= chunk_size_tokens:
        raise ValueError(
            "CHUNK_OVERLAP_TOKENS must be non-negative and smaller than CHUNK_SIZE_TOKENS."
        )

    embedding_batch_size = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
    if embedding_batch_size < 1:
        raise ValueError("EMBEDDING_BATCH_SIZE must be positive.")
    embedding_device = os.getenv("EMBEDDING_DEVICE", "auto").lower()
    if embedding_device not in {"auto", "cpu", "cuda"}:
        raise ValueError("EMBEDDING_DEVICE must be auto, cpu, or cuda.")
    embedding_model_name = os.getenv(
        "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
    ).strip()
    if not embedding_model_name:
        raise ValueError("EMBEDDING_MODEL_NAME must not be empty.")
    embedding_model_revision = os.getenv(
        "EMBEDDING_MODEL_REVISION", DEFAULT_EMBEDDING_MODEL_REVISION
    ).strip().lower()
    if not re.fullmatch(r"[0-9a-f]{40}", embedding_model_revision):
        raise ValueError("EMBEDDING_MODEL_REVISION must be a 40-character commit SHA.")
    chroma_collection_prefix = os.getenv(
        "CHROMA_COLLECTION_PREFIX", "document_chunks"
    ).strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,39}[a-z0-9]", chroma_collection_prefix):
        raise ValueError("CHROMA_COLLECTION_PREFIX must be 3-41 safe collection-name characters.")
    if ".." in chroma_collection_prefix:
        raise ValueError("CHROMA_COLLECTION_PREFIX must not contain consecutive periods.")
    chroma_distance_metric = os.getenv("CHROMA_DISTANCE_METRIC", "cosine").strip().lower()
    if chroma_distance_metric not in {"cosine", "l2", "ip"}:
        raise ValueError("CHROMA_DISTANCE_METRIC must be cosine, l2, or ip.")
    retrieval_default_top_k = int(os.getenv("RETRIEVAL_DEFAULT_TOP_K", "5"))
    if not 1 <= retrieval_default_top_k <= MAX_RETRIEVAL_TOP_K:
        raise ValueError(
            f"RETRIEVAL_DEFAULT_TOP_K must be between 1 and {MAX_RETRIEVAL_TOP_K}."
        )

    return Settings(
        app_title=os.getenv("APP_TITLE", "Document RAG API"),
        app_version=os.getenv("APP_VERSION", "0.1.0"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        cors_allowed_origins=origins,
        document_storage_dir=_configured_path(
            os.getenv("DOCUMENT_STORAGE_DIR"),
            BACKEND_DIR / "data" / "documents",
        ),
        document_database_path=_configured_path(
            os.getenv("DOCUMENT_DATABASE_PATH"),
            BACKEND_DIR / "data" / "documents.sqlite3",
        ),
        max_upload_size_bytes=max_upload_size_mb * 1024 * 1024,
        chunk_size_tokens=chunk_size_tokens,
        chunk_overlap_tokens=chunk_overlap_tokens,
        embedding_model_name=embedding_model_name,
        embedding_model_revision=embedding_model_revision,
        embedding_device=embedding_device,
        embedding_batch_size=embedding_batch_size,
        embedding_storage_dir=_configured_path(
            os.getenv("EMBEDDING_STORAGE_DIR"),
            BACKEND_DIR / "data" / "embeddings",
        ),
        chroma_persist_directory=_configured_path(
            os.getenv("CHROMA_PERSIST_DIRECTORY"),
            BACKEND_DIR / "data" / "chroma",
        ),
        chroma_collection_prefix=chroma_collection_prefix,
        chroma_distance_metric=chroma_distance_metric,
        retrieval_default_top_k=retrieval_default_top_k,
    )


def _configured_path(value: str | None, default: Path) -> Path:
    path = Path(value) if value else default
    if not path.is_absolute():
        path = BACKEND_DIR / path
    return path.resolve()
