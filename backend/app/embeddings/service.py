import logging
import math
from datetime import datetime, timezone
from typing import Callable, Mapping, Sequence
from uuid import NAMESPACE_URL, uuid5

from app.chunking.models import TextChunk
from app.embeddings.exceptions import (
    ChunksExceedModelLimit,
    EmbeddingInferenceError,
    InvalidEmbeddingInput,
    ModelUnavailable,
)
from app.embeddings.model_loader import SentenceModel, load_sentence_model
from app.embeddings.models import EmbeddingModelInfo, EmbeddingRecord

logger = logging.getLogger(__name__)
ModelLoader = Callable[[str, str], SentenceModel]


class EmbeddingService:
    def __init__(
        self,
        model_name: str,
        device: str = "auto",
        batch_size: int = 32,
        model_loader: ModelLoader = load_sentence_model,
    ) -> None:
        if batch_size < 1:
            raise ValueError("Embedding batch size must be positive.")
        self.model_name = model_name
        self.device_preference = device
        self.batch_size = batch_size
        self.model_loader = model_loader

    def model_info(self) -> EmbeddingModelInfo:
        model = self._load_model()
        dimension = model.get_sentence_embedding_dimension()
        max_seq_length = model.max_seq_length
        if not dimension or dimension < 1 or not max_seq_length or max_seq_length < 1:
            raise ModelUnavailable("The embedding model did not report a valid dimension and sequence limit.")
        actual_device = str(getattr(model, "device", self.device_preference))
        return EmbeddingModelInfo(
            model_name=self.model_name,
            embedding_dimension=int(dimension),
            max_seq_length=int(max_seq_length),
            device=actual_device,
        )

    def truncated_chunk_count(self, texts: Sequence[str]) -> tuple[int, int]:
        model = self._load_model()
        max_seq_length = model.max_seq_length
        if not max_seq_length:
            raise ModelUnavailable("The embedding model did not report a maximum sequence length.")
        lengths = [_encoded_token_count(model, text) for text in texts]
        return sum(length > max_seq_length for length in lengths), int(max_seq_length)

    def embed_chunks(self, chunks: Sequence[TextChunk]) -> list[EmbeddingRecord]:
        if not chunks:
            raise InvalidEmbeddingInput("At least one chunk is required.")
        if any(not chunk.text.strip() for chunk in chunks):
            raise InvalidEmbeddingInput("Chunks must contain non-whitespace text.")
        if len({chunk.chunk_id for chunk in chunks}) != len(chunks):
            raise InvalidEmbeddingInput("Chunk identifiers must be unique.")

        model = self._load_model()
        info = self.model_info()
        input_texts = [chunk.text for chunk in chunks]
        lengths = [_encoded_token_count(model, text) for text in input_texts]
        truncated_count = sum(length > info.max_seq_length for length in lengths)
        if truncated_count:
            raise ChunksExceedModelLimit(truncated_count, len(chunks), info.max_seq_length)

        try:
            raw_vectors = model.encode(
                input_texts,
                batch_size=self.batch_size,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=False,
            )
            vectors = raw_vectors.tolist() if hasattr(raw_vectors, "tolist") else list(raw_vectors)
            if len(vectors) != len(chunks):
                raise ValueError("The model returned a different number of vectors than inputs.")
            records = []
            generated_at = datetime.now(timezone.utc).isoformat()
            for chunk, vector in zip(chunks, vectors, strict=True):
                values = [float(value) for value in vector]
                if len(values) != info.embedding_dimension:
                    raise ValueError("The model returned a vector with an unexpected dimension.")
                if not all(math.isfinite(value) for value in values):
                    raise ValueError("The model returned non-finite vector values.")
                embedding_id = str(
                    uuid5(
                        NAMESPACE_URL,
                        f"document-rag:{chunk.document_id}:{chunk.chunk_id}:{self.model_name}",
                    )
                )
                records.append(
                    EmbeddingRecord(
                        embedding_id=embedding_id,
                        chunk_id=chunk.chunk_id,
                        document_id=chunk.document_id,
                        chunk_index=chunk.chunk_index,
                        page_number=chunk.page_number,
                        page_start=chunk.page_start,
                        page_end=chunk.page_end,
                        original_filename=chunk.original_filename,
                        embedding_model=self.model_name,
                        embedding_dimension=info.embedding_dimension,
                        max_seq_length=info.max_seq_length,
                        token_count=lengths[len(records)],
                        vector=values,
                        generated_at=generated_at,
                    )
                )
            return records
        except (ChunksExceedModelLimit, InvalidEmbeddingInput, ModelUnavailable):
            raise
        except Exception as error:
            logger.error(
                "embedding_inference_failed",
                extra={"event": "embeddings.inference_failed", "error_type": type(error).__name__},
            )
            raise EmbeddingInferenceError("The embedding model could not encode the document chunks.") from error

    def _load_model(self) -> SentenceModel:
        try:
            return self.model_loader(self.model_name, self.device_preference)
        except ModelUnavailable:
            raise
        except Exception as error:
            logger.error(
                "embedding_model_initialization_failed",
                extra={"event": "embeddings.model_initialization_failed", "error_type": type(error).__name__},
            )
            raise ModelUnavailable("The embedding model could not be initialized.") from error


def _encoded_token_count(model: SentenceModel, text: str) -> int:
    tokenizer = model.tokenizer
    try:
        encoded = tokenizer(text, add_special_tokens=True, truncation=False)  # type: ignore[operator]
        input_ids = encoded["input_ids"]  # type: ignore[index]
        if input_ids and isinstance(input_ids[0], (list, tuple)):
            input_ids = input_ids[0]
        return len(input_ids)
    except Exception as error:
        raise ModelUnavailable("The model tokenizer could not measure chunk input length.") from error
