import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")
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
    embedding_device: str
    embedding_batch_size: int
    embedding_storage_dir: Path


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
        embedding_device=embedding_device,
        embedding_batch_size=embedding_batch_size,
        embedding_storage_dir=_configured_path(
            os.getenv("EMBEDDING_STORAGE_DIR"),
            BACKEND_DIR / "data" / "embeddings",
        ),
    )


def _configured_path(value: str | None, default: Path) -> Path:
    path = Path(value) if value else default
    if not path.is_absolute():
        path = BACKEND_DIR / path
    return path.resolve()
