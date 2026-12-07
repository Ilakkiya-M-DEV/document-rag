from typing import Literal

from pydantic import BaseModel

from app.chunking.models import TextChunk


class ChunkMetadata(BaseModel):
    chunk_id: str
    document_id: str
    chunk_index: int
    page_number: int | None
    page_start: int | None
    page_end: int | None
    text: str
    token_count: int
    original_filename: str

    @classmethod
    def from_chunk(cls, chunk: TextChunk) -> "ChunkMetadata":
        return cls.model_validate(chunk)


class ChunkListResponse(BaseModel):
    document_id: str
    chunking_status: Literal["not_started", "processing", "completed", "failed"]
    total_chunks: int
    chunks: list[ChunkMetadata]
