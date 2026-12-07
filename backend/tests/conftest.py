from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_document_service
from app.main import app
from app.services.document_service import DocumentService


@pytest.fixture
def document_service(tmp_path: Path) -> DocumentService:
    return DocumentService(
        storage_dir=tmp_path / "documents",
        database_path=tmp_path / "documents.sqlite3",
        max_upload_size_bytes=1024 * 1024,
    )


@pytest.fixture
def api_client(document_service: DocumentService):
    app.dependency_overrides[get_document_service] = lambda: document_service
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def make_pdf(*page_texts: str, password: str | None = None) -> bytes:
    document = fitz.open()
    for text in page_texts:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
    encryption = fitz.PDF_ENCRYPT_AES_256 if password else fitz.PDF_ENCRYPT_NONE
    payload = document.tobytes(
        encryption=encryption,
        owner_pw="owner-password" if password else "",
        user_pw=password or "",
    )
    document.close()
    return payload
