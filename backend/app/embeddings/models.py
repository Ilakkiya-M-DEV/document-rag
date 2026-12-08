from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingModelInfo:
    model_name: str
    embedding_dimension: int
    max_seq_length: int
    device: str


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


@dataclass(frozen=True)
class EmbeddingBatch:
    document_id: str
    chunks_processed: int
    embedding_count: int
    embedding_model: str
    embedding_dimension: int | None
    max_seq_length: int | None
    truncated_chunk_count: int
    processing_status: str
