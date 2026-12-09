from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingModelInfo:
    model_name: str
    model_revision: str
    embedding_dimension: int
    max_seq_length: int
    device: str
    sentence_transformers_version: str | None
    transformers_version: str | None
    torch_version: str | None
    tokenizer_class: str
    module_types: tuple[str, ...]
    pooling_modes: tuple[str, ...]
    has_normalize_module: bool


@dataclass(frozen=True)
class EmbeddingRecord:
    embedding_id: str
    chunk_id: str
    document_id: str
    chunk_index: int
    page_number: int | None
    page_start: int | None
    page_end: int | None
    original_filename: str
    embedding_model: str
    embedding_dimension: int
    max_seq_length: int
    token_count: int
    vector: list[float]
    generated_at: str
    model_revision: str | None = None
    sentence_transformers_version: str | None = None
    transformers_version: str | None = None
    torch_version: str | None = None


@dataclass(frozen=True)
class EmbeddingBatch:
    document_id: str
    chunks_processed: int
    embedding_count: int
    embedding_model: str
    model_revision: str
    embedding_dimension: int | None
    max_seq_length: int | None
    sentence_transformers_version: str | None
    transformers_version: str | None
    torch_version: str | None
    truncated_chunk_count: int
    processing_status: str
    vector_storage_status: str = "empty"
    collection_name: str | None = None
    stored_embedding_count: int = 0
    collection_record_count: int = 0
    distance_metric: str = "cosine"
