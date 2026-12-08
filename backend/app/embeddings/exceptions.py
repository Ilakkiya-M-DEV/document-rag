from app.ingestion.exceptions import DocumentError


class InvalidEmbeddingInput(DocumentError):
    status_code = 422


class ChunksNotReady(DocumentError):
    status_code = 409


class ModelUnavailable(DocumentError):
    status_code = 503


class EmbeddingInferenceError(DocumentError):
    status_code = 503


class EmbeddingStorageError(DocumentError):
    status_code = 500


class ChunksExceedModelLimit(DocumentError):
    status_code = 422

    def __init__(self, count: int, total: int, max_sequence_length: int) -> None:
        percentage = count / total * 100 if total else 0.0
        super().__init__(
            f"{count} of {total} chunks ({percentage:.1f}%) exceed the model's "
            f"{max_sequence_length}-token limit including special tokens. No "
            "embeddings were generated. Reduce CHUNK_SIZE_TOKENS and re-chunk the document."
        )
        self.count = count
        self.total = total
        self.percentage = percentage
        self.max_sequence_length = max_sequence_length
