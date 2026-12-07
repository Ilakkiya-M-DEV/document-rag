class DocumentError(Exception):
    """Expected document request failure with a safe public message."""

    status_code = 400

    def __init__(self, detail: str, status_code: int | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code


class UnsupportedDocumentType(DocumentError):
    status_code = 415


class InvalidDocument(DocumentError):
    status_code = 422


class EmptyDocument(DocumentError):
    status_code = 400


class DocumentTooLarge(DocumentError):
    status_code = 413


class DocumentNotFound(DocumentError):
    status_code = 404


class DocumentStorageError(DocumentError):
    status_code = 500
