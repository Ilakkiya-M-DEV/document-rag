from app.ingestion.exceptions import DocumentError


class RetrievalNotReady(DocumentError):
    status_code = 409


class IncompatibleEmbeddingSpace(DocumentError):
    status_code = 409


class RetrievalStorageError(DocumentError):
    status_code = 503
