from pydantic import BaseModel, Field, field_validator

from app.core.config import MAX_RETRIEVAL_QUERY_LENGTH, MAX_RETRIEVAL_TOP_K
from app.retrieval.models import RetrievalResponse


class RetrievalRequest(BaseModel):
    query: str = Field(min_length=1, max_length=MAX_RETRIEVAL_QUERY_LENGTH)
    top_k: int | None = Field(default=None, ge=1, le=MAX_RETRIEVAL_TOP_K, strict=True)

    @field_validator("query")
    @classmethod
    def validate_query_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("The search query must contain non-whitespace text.")
        return value


class RetrievedChunkResponse(BaseModel):
    embedding_id: str
    document_id: str
    chunk_id: str
    chunk_index: int
    page_number: int | None
    page_start: int | None
    page_end: int | None
    original_filename: str
    text: str
    distance: float


class RetrievalResponseSchema(BaseModel):
    query: str
    document_id: str
    document_filename: str
    embedding_model: str
    model_revision: str
    collection_name: str
    distance_metric: str
    requested_top_k: int
    result_count: int
    stale_references_skipped: int
    results: list[RetrievedChunkResponse]

    @classmethod
    def from_result(cls, result: RetrievalResponse) -> "RetrievalResponseSchema":
        return cls(
            query=result.query,
            document_id=result.document_id,
            document_filename=result.document_filename,
            embedding_model=result.embedding_model,
            model_revision=result.model_revision,
            collection_name=result.collection_name,
            distance_metric=result.distance_metric,
            requested_top_k=result.requested_top_k,
            result_count=result.result_count,
            stale_references_skipped=result.stale_references_skipped,
            results=[
                RetrievedChunkResponse(
                    embedding_id=item.embedding_id,
                    document_id=item.document_id,
                    chunk_id=item.chunk_id,
                    chunk_index=item.chunk_index,
                    page_number=item.page_number,
                    page_start=item.page_start,
                    page_end=item.page_end,
                    original_filename=item.original_filename,
                    text=item.text,
                    distance=item.distance,
                )
                for item in result.results
            ],
        )
