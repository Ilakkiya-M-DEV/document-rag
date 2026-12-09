import json
import logging
import math
import os
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any, Protocol
from uuid import UUID

from app.embeddings.exceptions import EmbeddingStorageError
from app.embeddings.models import EmbeddingRecord

logger = logging.getLogger(__name__)
ARTIFACT_FORMAT_VERSION = 2
SUPPORTED_ARTIFACT_FORMAT_VERSIONS = {1, ARTIFACT_FORMAT_VERSION}


class EmbeddingArtifactStore(Protocol):
    def write(self, document_id: str, records: list[EmbeddingRecord]) -> None: ...

    def read(self, document_id: str) -> list[EmbeddingRecord] | None: ...

    def delete(self, document_id: str) -> None: ...


class LocalEmbeddingArtifactStore:
    """Atomically replace one JSON artifact per document outside upload storage."""

    def __init__(self, storage_dir: Path) -> None:
        self.storage_dir = storage_dir

    def write(self, document_id: str, records: list[EmbeddingRecord]) -> None:
        destination = self._path_for(document_id)
        _validate_records(document_id, records)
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
            payload.get("format_version") not in SUPPORTED_ARTIFACT_FORMAT_VERSIONS
            or payload.get("document_id") != document_id
            or not isinstance(payload.get("records"), list)
        ):
            raise EmbeddingStorageError(
                "The saved embedding artifact is invalid. Regenerate embeddings to replace it."
            )
        try:
            artifact_version = payload["format_version"]
            records = []
            for raw_record in payload["records"]:
                if not isinstance(raw_record, dict):
                    raise TypeError("Embedding record must be an object.")
                record = dict(raw_record)
                provenance_fields = {
                    "model_revision",
                    "sentence_transformers_version",
                    "transformers_version",
                    "torch_version",
                }
                if artifact_version == 1:
                    for field in provenance_fields:
                        record.setdefault(field, None)
                elif not provenance_fields.issubset(record):
                    raise TypeError("Version 2 records must include model provenance fields.")
                records.append(EmbeddingRecord(**record))
            _validate_records(document_id, records)
            return records
        except (TypeError, KeyError, ValueError) as error:
            raise EmbeddingStorageError(
                "The saved embedding artifact is invalid. Regenerate embeddings to replace it."
            ) from error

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


def _validate_records(document_id: str, records: list[EmbeddingRecord]) -> None:
    chunk_ids: set[str] = set()
    for record in records:
        if record.document_id != document_id:
            raise EmbeddingStorageError("Embedding records must belong to their artifact document.")
        if record.chunk_id in chunk_ids:
            raise EmbeddingStorageError("An artifact cannot contain duplicate chunk embeddings.")
        chunk_ids.add(record.chunk_id)
        if not isinstance(record.embedding_dimension, int) or record.embedding_dimension < 1:
            raise EmbeddingStorageError("An embedding vector has an invalid dimension.")
        if len(record.vector) != record.embedding_dimension:
            raise EmbeddingStorageError("An embedding vector has an invalid dimension.")
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            for value in record.vector
        ):
            raise EmbeddingStorageError("An embedding vector contains invalid values.")
        if not all(math.isfinite(value) for value in record.vector):
            raise EmbeddingStorageError("An embedding vector contains non-finite values.")
