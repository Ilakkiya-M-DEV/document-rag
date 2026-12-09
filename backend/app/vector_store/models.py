import hashlib
import json
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class EmbeddingSpace:
    model_name: str
    model_revision: str
    embedding_dimension: int
    sentence_transformers_version: str
    transformers_version: str
    torch_version: str

    def metadata(self, distance_metric: str) -> dict[str, str | int]:
        return {
            "embedding_space_id": self.identity,
            "model_name": self.model_name,
            "model_revision": self.model_revision,
            "embedding_dimension": self.embedding_dimension,
            "sentence_transformers_version": self.sentence_transformers_version,
            "transformers_version": self.transformers_version,
            "torch_version": self.torch_version,
            "distance_metric": distance_metric,
        }

    @property
    def identity(self) -> str:
        encoded = json.dumps(self.__dict__, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CollectionSummary:
    name: str
    embedding_model: str
    model_revision: str
    embedding_dimension: int
    distance_metric: str
    record_count: int


@dataclass(frozen=True)
class VectorSearchMatch:
    embedding_id: str
    document_id: str
    chunk_id: str
    metadata: dict[str, str | int | float | bool]
    distance: float


@dataclass(frozen=True)
class VectorSearchPage:
    collection_name: str
    distance_metric: str
    results: tuple[VectorSearchMatch, ...]


@dataclass(frozen=True)
class VectorStorageSummary:
    status: Literal["empty", "ready", "partial"]
    collection_name: str | None
    stored_embedding_count: int
    collection_record_count: int
    embedding_model: str | None
    model_revision: str | None
    embedding_dimension: int | None
    distance_metric: str


@dataclass(frozen=True)
class MigrationIssue:
    embedding_id: str | None
    reason: str


@dataclass(frozen=True)
class MigrationReport:
    document_id: str
    imported_count: int
    skipped_count: int
    failed_count: int
    issues: tuple[MigrationIssue, ...]
