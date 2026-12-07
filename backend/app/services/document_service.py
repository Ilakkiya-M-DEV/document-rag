import logging
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from app.ingestion.exceptions import (
    DocumentNotFound,
    DocumentStorageError,
    InvalidDocument,
    UnsupportedDocumentType,
)
from app.ingestion.extractors import extract_pdf, extract_txt, validate_file_signature
from app.ingestion.models import DocumentRecord, DocumentType, ExtractedPage
from app.ingestion.repository import SQLiteDocumentRepository
from app.ingestion.storage import LocalDocumentStorage

logger = logging.getLogger(__name__)
SUPPORTED_TYPES: dict[str, DocumentType] = {".pdf": "pdf", ".txt": "txt"}
FILENAME_MAX_LENGTH = 255


def sanitize_filename(filename: str | None) -> str:
    """Keep a safe display basename; this value is never used as a storage path."""
    if not filename:
        raise InvalidDocument("A filename is required.", status_code=400)

    basename = filename.replace("\\", "/").rsplit("/", maxsplit=1)[-1]
    basename = unicodedata.normalize("NFKC", basename)
    basename = "".join(character for character in basename if character.isprintable())
    basename = re.sub(r"[<>:\"|?*]", "_", basename).strip(" .")
    if not basename or basename in {".", ".."}:
        raise InvalidDocument("The filename is invalid.", status_code=400)

    if len(basename) > FILENAME_MAX_LENGTH:
        suffix = Path(basename).suffix
        if len(suffix) >= FILENAME_MAX_LENGTH:
            basename = basename[: FILENAME_MAX_LENGTH - 1]
        else:
            stem = basename[: -len(suffix)] if suffix else basename
            basename = f"{stem[:FILENAME_MAX_LENGTH - len(suffix)]}{suffix}"
    return basename


class DocumentService:
    """Coordinate validation, extraction, durable storage, and registry updates."""

    def __init__(
        self,
        storage_dir: Path,
        database_path: Path,
        max_upload_size_bytes: int,
    ) -> None:
        self.storage = LocalDocumentStorage(storage_dir)
        self.repository = SQLiteDocumentRepository(database_path)
        self.max_upload_size_bytes = max_upload_size_bytes

    def upload(self, filename: str | None, source: BinaryIO) -> DocumentRecord:
        safe_filename = sanitize_filename(filename)
        extension = Path(safe_filename).suffix.lower()
        file_type = SUPPORTED_TYPES.get(extension)
        if file_type is None:
            raise UnsupportedDocumentType(
                "Only PDF and TXT files are supported."
            )

        source.seek(0)
        staged_path, file_size = self.storage.stage_upload(
            source,
            self.max_upload_size_bytes,
        )
        stored_filename: str | None = None
        try:
            validate_file_signature(staged_path, file_type)
            extracted = (
                extract_pdf(staged_path)
                if file_type == "pdf"
                else extract_txt(staged_path)
            )

            document_id = str(uuid4())
            stored_filename = self.storage.commit_upload(
                staged_path,
                document_id,
                extension,
            )
            record = DocumentRecord(
                document_id=document_id,
                original_filename=safe_filename,
                stored_filename=stored_filename,
                file_type=file_type,
                file_size=file_size,
                uploaded_at=datetime.now(timezone.utc).isoformat(),
                processing_status="completed",
                page_count=extracted.page_count,
                extraction_status="completed",
            )
            try:
                self.repository.create_document(record, extracted.pages)
            except sqlite3.Error as error:
                self.storage.delete_stored_file(stored_filename)
                logger.error(
                    "document_registry_write_failed",
                    extra={
                        "event": "documents.registry_write_failed",
                        "error_type": type(error).__name__,
                    },
                )
                raise DocumentStorageError(
                    "Document metadata could not be saved."
                ) from error

            logger.info(
                "document_ingested",
                extra={
                    "event": "documents.ingested",
                    "document_id": document_id,
                    "file_type": file_type,
                    "file_size": file_size,
                },
            )
            return record
        finally:
            self.storage.discard_staged(staged_path)

    def list_documents(self) -> list[DocumentRecord]:
        return self.repository.list_documents()

    def get_document(self, document_id: str) -> DocumentRecord:
        record = self.repository.get_document(document_id)
        if record is None:
            raise DocumentNotFound("Document not found.")
        return record

    def get_extracted_pages(self, document_id: str) -> list[ExtractedPage]:
        if self.repository.get_document(document_id) is None:
            raise DocumentNotFound("Document not found.")
        return self.repository.get_extracted_pages(document_id)

    def delete_document(self, document_id: str) -> None:
        record = self.repository.get_document(document_id)
        if record is None:
            raise DocumentNotFound("Document not found.")

        quarantine_path = self.storage.quarantine(record.stored_filename)
        try:
            deleted = self.repository.delete_document(document_id)
        except sqlite3.Error as error:
            if quarantine_path is not None:
                self.storage.restore_quarantined(
                    quarantine_path,
                    record.stored_filename,
                )
            logger.error(
                "document_registry_delete_failed",
                extra={
                    "event": "documents.registry_delete_failed",
                    "document_id": document_id,
                    "error_type": type(error).__name__,
                },
            )
            raise DocumentStorageError(
                "Document metadata could not be deleted."
            ) from error

        if not deleted:
            if quarantine_path is not None:
                self.storage.restore_quarantined(
                    quarantine_path,
                    record.stored_filename,
                )
            raise DocumentNotFound("Document not found.")

        if quarantine_path is not None:
            self.storage.discard_quarantined(quarantine_path)
        logger.info(
            "document_deleted",
            extra={"event": "documents.deleted", "document_id": document_id},
        )
