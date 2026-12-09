import math
import re
from typing import Protocol

from app.chunking.models import TextChunk
from app.embeddings.exceptions import EmbeddingStorageError
from app.embeddings.models import EmbeddingRecord
from app.embeddings.storage import EmbeddingArtifactStore
from app.ingestion.exceptions import DocumentError
from app.vector_store.exceptions import VectorStoreError
from app.vector_store.models import MigrationIssue, MigrationReport
from app.vector_store.protocol import VectorStore


class ChunkSource(Protocol):
    def list_chunks(self, document_id: str) -> tuple[str, list[TextChunk]]: ...


class EmbeddingMigrationService:
    def __init__(self, artifacts: EmbeddingArtifactStore, chunks: ChunkSource, vectors: VectorStore) -> None:
        self.artifacts = artifacts
        self.chunks = chunks
        self.vectors = vectors

    def migrate_document(self, document_id: str) -> MigrationReport:
        try:
            records = self.artifacts.read(document_id)
        except EmbeddingStorageError:
            return MigrationReport(document_id, 0, 0, 1, (MigrationIssue(None, "JSON artifact is invalid or unreadable."),))
        if not records:
            return MigrationReport(document_id, 0, 0, 0, (MigrationIssue(None, "No JSON embedding artifact exists."),))

        chunk_status, chunks = self.chunks.list_chunks(document_id)
        available_chunks = {chunk.chunk_id for chunk in chunks} if chunk_status == "completed" else set()
        issues: list[MigrationIssue] = []
        identity = None
        compatible: list[EmbeddingRecord] = []
        for record in records:
            reason = _incompatibility(record, document_id)
            if reason is None and record.chunk_id not in available_chunks:
                reason = "Referenced chunk is missing or no longer current."
            if reason is None:
                current_identity = (
                    record.embedding_model, record.model_revision, record.embedding_dimension,
                    record.sentence_transformers_version, record.transformers_version, record.torch_version,
                )
                if identity is not None and current_identity != identity:
                    reason = "Artifact contains more than one incompatible embedding space."
                else:
                    identity = current_identity
            if reason is None:
                compatible.append(record)
            else:
                issues.append(MigrationIssue(record.embedding_id, reason))

        imported = 0
        failed = 0
        if compatible:
            try:
                imported = self.vectors.upsert_records(compatible)
            except (VectorStoreError, DocumentError):
                failed = len(compatible)
                issues.append(MigrationIssue(None, "Compatible records could not be imported; retry migration."))
        return MigrationReport(
            document_id=document_id,
            imported_count=imported,
            skipped_count=len(records) - len(compatible),
            failed_count=failed,
            issues=tuple(issues),
        )


def _incompatibility(record: EmbeddingRecord, document_id: str) -> str | None:
    if record.document_id != document_id:
        return "Record belongs to a different document."
    if not record.embedding_id or not record.chunk_id:
        return "Record is missing its embedding or chunk identifier."
    if not record.embedding_model or not record.model_revision or not re.fullmatch(r"[0-9a-f]{40}", record.model_revision):
        return "Model name or immutable model revision is missing."
    if any(not getattr(record, field) for field in ("sentence_transformers_version", "transformers_version", "torch_version")):
        return "Library provenance is incomplete."
    if record.embedding_dimension < 1 or len(record.vector) != record.embedding_dimension:
        return "Embedding dimension does not match the vector."
    if any(not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) for value in record.vector):
        return "Vector contains invalid or non-finite values."
    return None
