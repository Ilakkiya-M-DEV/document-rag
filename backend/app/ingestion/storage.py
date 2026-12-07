import os
import tempfile
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from app.ingestion.exceptions import (
    DocumentStorageError,
    DocumentTooLarge,
    EmptyDocument,
)

UPLOAD_CHUNK_SIZE = 64 * 1024


class LocalDocumentStorage:
    """Store originals under UUID names, separate from application source."""

    def __init__(self, storage_dir: Path) -> None:
        self.storage_dir = storage_dir
        self.staging_dir = storage_dir / ".staging"

    def stage_upload(self, source: BinaryIO, max_size_bytes: int) -> tuple[Path, int]:
        self.staging_dir.mkdir(parents=True, exist_ok=True)
        handle = tempfile.NamedTemporaryFile(
            mode="wb",
            prefix="upload-",
            suffix=".tmp",
            dir=self.staging_dir,
            delete=False,
        )
        staging_path = Path(handle.name)
        file_size = 0

        try:
            with handle:
                while chunk := source.read(UPLOAD_CHUNK_SIZE):
                    file_size += len(chunk)
                    if file_size > max_size_bytes:
                        raise DocumentTooLarge(
                            f"The file exceeds the {max_size_bytes // (1024 * 1024)} MB upload limit."
                        )
                    handle.write(chunk)

            if file_size == 0:
                raise EmptyDocument("The uploaded file is empty.")
            return staging_path, file_size
        except Exception:
            staging_path.unlink(missing_ok=True)
            raise

    def commit_upload(
        self, staging_path: Path, document_id: str, extension: str
    ) -> str:
        stored_filename = f"{document_id}{extension}"
        destination = self.storage_dir / stored_filename
        created_destination = False
        try:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
            os.link(staging_path, destination)
            created_destination = True
            staging_path.unlink()
        except FileExistsError as error:
            raise DocumentStorageError("A storage identifier collision occurred.") from error
        except OSError as error:
            if created_destination:
                destination.unlink(missing_ok=True)
            raise DocumentStorageError("The uploaded file could not be stored.") from error
        return stored_filename

    def discard_staged(self, staging_path: Path) -> None:
        staging_path.unlink(missing_ok=True)

    def delete_stored_file(self, stored_filename: str) -> None:
        path = self._stored_path(stored_filename)
        try:
            path.unlink(missing_ok=True)
        except OSError as error:
            raise DocumentStorageError("The uploaded file could not be removed.") from error

    def quarantine(self, stored_filename: str) -> Path | None:
        source = self._stored_path(stored_filename)
        if not source.exists():
            return None

        quarantine_path = self.staging_dir / f"delete-{uuid4().hex}.tmp"
        self.staging_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.replace(source, quarantine_path)
        except OSError as error:
            raise DocumentStorageError("The document could not be prepared for deletion.") from error
        return quarantine_path

    def restore_quarantined(self, quarantine_path: Path, stored_filename: str) -> None:
        destination = self._stored_path(stored_filename)
        try:
            os.link(quarantine_path, destination)
            quarantine_path.unlink()
        except OSError as error:
            raise DocumentStorageError("The document file could not be restored.") from error

    def discard_quarantined(self, quarantine_path: Path) -> None:
        try:
            quarantine_path.unlink(missing_ok=True)
        except OSError:
            # The database record is already deleted; a stale staging file is safe
            # to clean manually and is never returned by any API.
            return

    def file_exists(self, stored_filename: str) -> bool:
        return self._stored_path(stored_filename).is_file()

    def _stored_path(self, stored_filename: str) -> Path:
        filename = Path(stored_filename)
        if (
            filename.name != stored_filename
            or filename.suffix.lower() not in {".pdf", ".txt"}
        ):
            raise DocumentStorageError("The stored document reference is invalid.")
        return self.storage_dir / stored_filename
