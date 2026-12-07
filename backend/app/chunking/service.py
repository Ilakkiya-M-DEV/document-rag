import logging
from typing import Protocol
from uuid import NAMESPACE_URL, uuid5

from app.chunking.config import ChunkingConfig
from app.chunking.models import TextChunk, TextPage
from app.chunking.recursive_splitter import split_text
from app.chunking.repository import SQLiteChunkRepository
from app.ingestion.exceptions import EmptyDocument, InvalidDocument
from app.ingestion.models import DocumentRecord, ExtractedPage

logger = logging.getLogger(__name__)


class DocumentSource(Protocol):
    def get_document(self, document_id: str) -> DocumentRecord: ...

    def get_extracted_pages(self, document_id: str) -> list[ExtractedPage]: ...


class ChunkingService:
    def __init__(
        self,
        documents: DocumentSource,
        repository: SQLiteChunkRepository,
        config: ChunkingConfig,
    ) -> None:
        self.documents = documents
        self.repository = repository
        self.config = config

    def chunk_document(self, document_id: str) -> list[TextChunk]:
        document = self.documents.get_document(document_id)
        if document.processing_status != "completed" or document.extraction_status != "completed":
            raise InvalidDocument("The document has not completed text extraction.")
        pages = self.documents.get_extracted_pages(document_id)
        if not pages or not any(page.extracted_text.strip() for page in pages):
            self.repository.set_status(document_id, "failed")
            raise EmptyDocument("The document has no extracted text to chunk.")

        self.repository.set_status(document_id, "processing")
        try:
            source_text, page_ranges = _join_pages(
                [TextPage(page.page_number, page.extracted_text) for page in pages]
            )
            segments = split_text(source_text, self.config)
            chunks: list[TextChunk] = []
            for index, segment in enumerate(segments):
                relevant_pages = [
                    number
                    for start, end, number in page_ranges
                    if number is not None and segment.start_offset < end and segment.end_offset > start
                ]
                page_start = min(relevant_pages) if relevant_pages else None
                page_end = max(relevant_pages) if relevant_pages else None
                chunk_id = str(
                    uuid5(NAMESPACE_URL, f"document-rag:{document_id}:{index}:{segment.text}")
                )
                chunks.append(
                    TextChunk(
                        chunk_id=chunk_id,
                        document_id=document_id,
                        chunk_index=index,
                        page_number=page_start,
                        page_start=page_start,
                        page_end=page_end,
                        text=segment.text,
                        token_count=segment.token_count,
                        original_filename=document.original_filename,
                    )
                )
            self.repository.replace_chunks(document_id, chunks)
        except Exception:
            self.repository.set_status(document_id, "failed")
            raise

        logger.info(
            "document_chunked",
            extra={"event": "documents.chunked", "document_id": document_id, "chunk_count": len(chunks)},
        )
        return chunks

    def list_chunks(self, document_id: str) -> tuple[str, list[TextChunk]]:
        self.documents.get_document(document_id)
        return self.repository.get_status(document_id)[0], self.repository.get_chunks(document_id)


def _join_pages(pages: list[TextPage]) -> tuple[str, list[tuple[int, int, int | None]]]:
    parts: list[str] = []
    ranges: list[tuple[int, int, int | None]] = []
    offset = 0
    for index, page in enumerate(pages):
        if index:
            parts.append("\n\n")
            offset += 2
        start = offset
        parts.append(page.text)
        offset += len(page.text)
        ranges.append((start, offset, page.page_number))
    return "".join(parts), ranges
