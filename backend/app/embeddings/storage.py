import json
import logging
import os
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any
from uuid import UUID

from app.embeddings.exceptions import EmbeddingStorageError
from app.embeddings.models import EmbeddingRecord

logger = logging.getLogger(__name__)
ARTIFACT_FORMAT_VERSION = 1


class LocalEmbeddingArtifactStore:
    """Atomically replace one JSON artifact per document outside upload storage."""

    def __init__(self, storage_dir: Path) -> None:
        self.storage_dir = storage_dir

    def write(self, document_id: str, records: list[EmbeddingRecord]) -> None:
        destination = self._path_for(document_id)
        payload = {
            "format_version": ARTIFACT_FORMAT_VERSION,
            "document_id": document_id,
            "records": [asdict(record) for record in records],
        }
        staging_path: Path | None = None
        try:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                prefix=f".{document_id}-",
                suffix=".tmp",
                dir=self.storage_dir,
                delete=False,
            ) as handle:
                staging_path = Path(handle.name)
                json.dump(payload, handle, ensure_ascii=False, allow_nan=False)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(staging_path, destination)
        except (OSError, TypeError, ValueError) as error:
            if staging_path is not None:
                try:
                    staging_path.unlink(missing_ok=True)
                except OSError:
                    logger.warning(
                        "embedding_temporary_file_cleanup_failed",
                        extra={"event": "embeddings.temporary_cleanup_failed"},
                    )
            logger.error(
                "embedding_artifact_write_failed",
                extra={"event": "embeddings.artifact_write_failed", "error_type": type(error).__name__},
            )
            raise EmbeddingStorageError("Embedding artifacts could not be saved.") from error

    def read(self, document_id: str) -> list[EmbeddingRecord] | None:
        path = self._path_for(document_id)
        try:
            with path.open("r", encoding="utf-8") as handle:
                payload: dict[str, Any] = json.load(handle)
        except FileNotFoundError:
            return None
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            logger.error(
                "embedding_artifact_read_failed",
                extra={"event": "embeddings.artifact_read_failed", "error_type": type(error).__name__},
            )
            raise EmbeddingStorageError("Embedding artifacts could not be read.") from error

        if not isinstance(payload, dict) or (
            payload.get("format_version") != ARTIFACT_FORMAT_VERSION
            or payload.get("document_id") != document_id
            or not isinstance(payload.get("records"), list)
        ):
            raise EmbeddingStorageError("The embedding artifact format is invalid.")
        try:
            return [EmbeddingRecord(**record) for record in payload["records"]]
        except (TypeError, KeyError) as error:
            raise EmbeddingStorageError("The embedding artifact contents are invalid.") from error

    def delete(self, document_id: str) -> None:
        try:
            self._path_for(document_id).unlink(missing_ok=True)
        except OSError as error:
            raise EmbeddingStorageError("Embedding artifacts could not be removed.") from error

    def _path_for(self, document_id: str) -> Path:
        try:
            safe_id = str(UUID(document_id))
        except ValueError as error:
            raise EmbeddingStorageError("The document identifier is invalid.") from error
        return self.storage_dir / f"{safe_id}.json"
