from dataclasses import dataclass


@dataclass(frozen=True)
class TextPage:
    page_number: int | None
    text: str


@dataclass(frozen=True)
class TextChunk:
    chunk_id: str
    document_id: str
    chunk_index: int
    page_number: int | None
    page_start: int | None
    page_end: int | None
    text: str
    token_count: int
    original_filename: str
