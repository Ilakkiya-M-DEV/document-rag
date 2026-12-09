from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievedChunk:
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


@dataclass(frozen=True)
class RetrievalResponse:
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
    results: tuple[RetrievedChunk, ...]
