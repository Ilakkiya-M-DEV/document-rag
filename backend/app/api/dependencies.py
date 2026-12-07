from app.core.config import get_settings
from app.services.document_service import DocumentService


def get_document_service() -> DocumentService:
    settings = get_settings()
    return DocumentService(
        storage_dir=settings.document_storage_dir,
        database_path=settings.document_database_path,
        max_upload_size_bytes=settings.max_upload_size_bytes,
    )
