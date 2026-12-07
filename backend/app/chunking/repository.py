import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.chunking.models import TextChunk


class SQLiteChunkRepository:
    """Persist inspectable chunks and their processing status in SQLite."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self._initialize()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS document_chunking (
                    document_id TEXT PRIMARY KEY REFERENCES documents(document_id) ON DELETE CASCADE,
                    status TEXT NOT NULL CHECK (status IN ('processing', 'completed', 'failed')),
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS document_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
                    chunk_index INTEGER NOT NULL,
                    page_number INTEGER,
                    page_start INTEGER,
                    page_end INTEGER,
                    text TEXT NOT NULL,
                    token_count INTEGER NOT NULL,
                    original_filename TEXT NOT NULL,
                    UNIQUE(document_id, chunk_index)
                )"""
            )

    def set_status(self, document_id: str, status: str) -> None:
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO document_chunking (document_id, status, chunk_count)
                   VALUES (?, ?, 0)
                   ON CONFLICT(document_id) DO UPDATE SET status=excluded.status,
                   updated_at=CURRENT_TIMESTAMP""",
                (document_id, status),
            )

    def replace_chunks(self, document_id: str, chunks: list[TextChunk]) -> None:
        with self._connection() as connection:
            connection.execute("DELETE FROM document_chunks WHERE document_id = ?", (document_id,))
            connection.executemany(
                """INSERT INTO document_chunks (
                    chunk_id, document_id, chunk_index, page_number, page_start,
                    page_end, text, token_count, original_filename
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (c.chunk_id, c.document_id, c.chunk_index, c.page_number,
                     c.page_start, c.page_end, c.text, c.token_count, c.original_filename)
                    for c in chunks
                ],
            )
            connection.execute(
                """INSERT INTO document_chunking (document_id, status, chunk_count)
                   VALUES (?, 'completed', ?)
                   ON CONFLICT(document_id) DO UPDATE SET status='completed',
                   chunk_count=excluded.chunk_count, updated_at=CURRENT_TIMESTAMP""",
                (document_id, len(chunks)),
            )

    def get_chunks(self, document_id: str) -> list[TextChunk]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM document_chunks WHERE document_id = ? ORDER BY chunk_index",
                (document_id,),
            ).fetchall()
        return [TextChunk(**dict(row)) for row in rows]

    def get_status(self, document_id: str) -> tuple[str, int]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT status, chunk_count FROM document_chunking WHERE document_id = ?",
                (document_id,),
            ).fetchone()
        return (row["status"], row["chunk_count"]) if row else ("not_started", 0)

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
