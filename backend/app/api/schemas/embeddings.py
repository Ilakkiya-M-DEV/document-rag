from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.embeddings.models import EmbeddingBatch, EmbeddingRecord
from app.vector_store.models import MigrationReport, VectorStorageSummary


class EmbeddingBatchSummary(BaseModel):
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
    processing_status: Literal["not_started", "completed", "partial"]
    vector_storage_status: Literal["empty", "ready", "partial"]
    collection_name: str | None
    stored_embedding_count: int
    collection_record_count: int
    distance_metric: str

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
    model_revision: str | None
    embedding_dimension: int
    max_seq_length: int
    sentence_transformers_version: str | None
    transformers_version: str | None
    torch_version: str | None
    token_count: int
    generated_at: datetime

    @classmethod
    def from_record(cls, record: EmbeddingRecord) -> "EmbeddingMetadata":
        return cls.model_validate(record)


class VectorStorageResponse(BaseModel):
    status: Literal["empty", "ready", "partial"]
    collection_name: str | None
    stored_embedding_count: int
    collection_record_count: int
    embedding_model: str | None
    model_revision: str | None
    embedding_dimension: int | None
    distance_metric: str

    @classmethod
    def from_summary(cls, summary: VectorStorageSummary) -> "VectorStorageResponse":
        return cls.model_validate(summary)


class EmbeddingInspectionResponse(BaseModel):
    summary: EmbeddingBatchSummary
    embeddings: list[EmbeddingMetadata]
    storage: VectorStorageResponse


class CollectionSummaryResponse(BaseModel):
    name: str
    embedding_model: str
    model_revision: str
    embedding_dimension: int
    distance_metric: str
    record_count: int


class VectorStorageOverview(BaseModel):
    total_embedding_count: int
    collections: list[CollectionSummaryResponse]


class MigrationIssueResponse(BaseModel):
    embedding_id: str | None
    reason: str


class EmbeddingMigrationResponse(BaseModel):
    document_id: str
    imported_count: int
    skipped_count: int
    failed_count: int
    issues: list[MigrationIssueResponse]

    @classmethod
    def from_report(cls, report: MigrationReport) -> "EmbeddingMigrationResponse":
        return cls(
            document_id=report.document_id,
            imported_count=report.imported_count,
            skipped_count=report.skipped_count,
            failed_count=report.failed_count,
            issues=[MigrationIssueResponse.model_validate(issue) for issue in report.issues],
        )


class EmbeddingVectorPreview(BaseModel):
    embedding: EmbeddingMetadata
    chunk_text: str
    vector_dimension: int
    vector_preview: list[float]
