from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.embeddings.models import EmbeddingBatch, EmbeddingRecord


class EmbeddingBatchSummary(BaseModel):
    document_id: str
    chunks_processed: int
    embedding_count: int
    embedding_model: str
    embedding_dimension: int | None
    max_seq_length: int | None
    truncated_chunk_count: int
    processing_status: Literal["not_started", "completed"]

    @classmethod
    def from_batch(cls, batch: EmbeddingBatch) -> "EmbeddingBatchSummary":
        return cls.model_validate(batch)


class EmbeddingMetadata(BaseModel):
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
    generated_at: datetime

    @classmethod
    def from_record(cls, record: EmbeddingRecord) -> "EmbeddingMetadata":
        return cls.model_validate(record)


class EmbeddingInspectionResponse(BaseModel):
    summary: EmbeddingBatchSummary
    embeddings: list[EmbeddingMetadata]


class EmbeddingVectorPreview(BaseModel):
    embedding: EmbeddingMetadata
    chunk_text: str
    vector_dimension: int
    vector_preview: list[float]
