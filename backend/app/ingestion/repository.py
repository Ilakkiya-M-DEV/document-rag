import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.ingestion.models import DocumentRecord, ExtractedPage


class SQLiteDocumentRepository:
    """Persist document metadata and extracted page text in local SQLite."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except sqlite3.Error:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    original_filename TEXT NOT NULL,
                    stored_filename TEXT NOT NULL UNIQUE,
                    file_type TEXT NOT NULL CHECK (file_type IN ('pdf', 'txt')),
                    file_size INTEGER NOT NULL CHECK (file_size > 0),
                    uploaded_at TEXT NOT NULL,
                    processing_status TEXT NOT NULL,
                    page_count INTEGER,
                    extraction_status TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS extracted_pages (
                    document_id TEXT NOT NULL,
                    page_number INTEGER,
                    extracted_text TEXT NOT NULL,
                    FOREIGN KEY (document_id)
                        REFERENCES documents(document_id)
                        ON DELETE CASCADE
                )
                """
            )

    def create_document(
        self, record: DocumentRecord, pages: tuple[ExtractedPage, ...]
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO documents (
                    document_id, original_filename, stored_filename, file_type,
                    file_size, uploaded_at, processing_status, page_count,
                    extraction_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.document_id,
                    record.original_filename,
                    record.stored_filename,
                    record.file_type,
                    record.file_size,
                    record.uploaded_at,
                    record.processing_status,
                    record.page_count,
                    record.extraction_status,
                ),
            )
            connection.executemany(
                """
                INSERT INTO extracted_pages (document_id, page_number, extracted_text)
                VALUES (?, ?, ?)
                """,
                [
                    (record.document_id, page.page_number, page.extracted_text)
                    for page in pages
                ],
            )

    def list_documents(self) -> list[DocumentRecord]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM documents ORDER BY uploaded_at DESC, document_id"
            ).fetchall()
        return [self._record_from_row(row) for row in rows]

    def get_document(self, document_id: str) -> DocumentRecord | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE document_id = ?",
                (document_id,),
            ).fetchone()
        return self._record_from_row(row) if row else None

    def get_extracted_pages(self, document_id: str) -> list[ExtractedPage]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT page_number, extracted_text
                FROM extracted_pages
                WHERE document_id = ?
                ORDER BY page_number IS NULL, page_number
                """,
                (document_id,),
            ).fetchall()
        return [
            ExtractedPage(
                page_number=row["page_number"],
                extracted_text=row["extracted_text"],
            )
            for row in rows
        ]

    def delete_document(self, document_id: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM documents WHERE document_id = ?",
                (document_id,),
            )
            return cursor.rowcount == 1

    @staticmethod
    def _record_from_row(row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            document_id=row["document_id"],
            original_filename=row["original_filename"],
            stored_filename=row["stored_filename"],
            file_type=row["file_type"],
            file_size=row["file_size"],
            uploaded_at=row["uploaded_at"],
            processing_status=row["processing_status"],
            page_count=row["page_count"],
            extraction_status=row["extraction_status"],
        )
