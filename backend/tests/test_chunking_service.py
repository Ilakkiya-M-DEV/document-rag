from datetime import datetime, timezone

import pytest

from app.chunking.config import ChunkingConfig
from app.chunking.repository import SQLiteChunkRepository
from app.chunking.service import ChunkingService
from app.ingestion.exceptions import EmptyDocument
from app.ingestion.models import DocumentRecord, ExtractedPage


def test_document_without_extracted_text_cannot_be_chunked(document_service):
    record = DocumentRecord(
        document_id="empty-document",
        original_filename="empty.txt",
        stored_filename="empty-document.txt",
        file_type="txt",
        file_size=1,
        uploaded_at=datetime.now(timezone.utc).isoformat(),
        processing_status="completed",
        page_count=None,
        extraction_status="completed",
    )
    document_service.repository.create_document(record, (ExtractedPage(None, " \n "),))
    service = ChunkingService(
        document_service,
        SQLiteChunkRepository(document_service.repository.database_path),
        ChunkingConfig(5, 1),
    )

    with pytest.raises(EmptyDocument, match="no extracted text"):
        service.chunk_document(record.document_id)

    assert service.list_chunks(record.document_id) == ("failed", [])
