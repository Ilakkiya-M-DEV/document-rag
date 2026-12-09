from app.ingestion.exceptions import DocumentError


class VectorStoreError(DocumentError):
    status_code = 503
