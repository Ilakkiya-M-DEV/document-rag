from dataclasses import dataclass
from typing import Literal

DocumentType = Literal["pdf", "txt"]


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int | None
    extracted_text: str


@dataclass(frozen=True)
class ExtractedDocument:
    pages: tuple[ExtractedPage, ...]
    page_count: int | None


@dataclass(frozen=True)
class DocumentRecord:
    document_id: str
    original_filename: str
    stored_filename: str
    file_type: DocumentType
    file_size: int
    uploaded_at: str
    processing_status: Literal["completed"]
    page_count: int | None
    extraction_status: Literal["completed"]
