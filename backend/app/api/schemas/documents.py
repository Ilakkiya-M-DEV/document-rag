from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.ingestion.models import DocumentRecord


class DocumentMetadata(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: str
    original_filename: str
    file_type: Literal["pdf", "txt"]
    file_size: int
    uploaded_at: datetime
    processing_status: Literal["completed"]
    page_count: int | None
    extraction_status: Literal["completed"]

    @classmethod
    def from_record(cls, record: DocumentRecord) -> "DocumentMetadata":
        return cls.model_validate(record)
