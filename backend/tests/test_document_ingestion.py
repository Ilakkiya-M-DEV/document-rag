from io import BytesIO
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.ingestion.exceptions import (
    DocumentTooLarge,
    EmptyDocument,
    InvalidDocument,
    UnsupportedDocumentType,
)
from app.ingestion.extractors import extract_pdf, extract_txt, validate_file_signature
from app.ingestion.text_normalizer import normalize_text
from app.services.document_service import DocumentService, sanitize_filename

from conftest import make_pdf


def test_valid_txt_is_normalized_and_stored_with_utf8_content(document_service):
    record = document_service.upload(
        "notes.txt",
        _binary_stream(b"\xef\xbb\xbfFirst line  \r\n\r\n\r\nSecond line\r\n"),
    )

    pages = document_service.get_extracted_pages(record.document_id)
    assert pages[0].page_number is None
    assert pages[0].extracted_text == "First line\n\nSecond line"
    assert record.page_count is None
    assert record.processing_status == "completed"


def test_pdf_extracts_one_based_page_text_and_preserves_empty_pages(document_service):
    record = document_service.upload(
        "report.pdf",
        _binary_stream(make_pdf("First page", "", "Third page")),
    )

    pages = document_service.get_extracted_pages(record.document_id)
    assert record.page_count == 3
    assert [(page.page_number, page.extracted_text) for page in pages] == [
        (1, "First page"),
        (2, ""),
        (3, "Third page"),
    ]


def test_pdf_with_no_extractable_text_is_rejected(tmp_path: Path):
    path = tmp_path / "blank.pdf"
    path.write_bytes(make_pdf("", ""))

    with pytest.raises(EmptyDocument, match="no extractable text"):
        extract_pdf(path)


def test_txt_decode_failure_is_reported(tmp_path: Path):
    path = tmp_path / "invalid.txt"
    path.write_bytes(b"valid-prefix\xffinvalid")

    with pytest.raises(InvalidDocument, match="UTF-8"):
        extract_txt(path)


def test_text_normalizer_preserves_paragraphs_and_reduces_blank_lines():
    assert normalize_text(" A  \r\n\r\n\r\n\tB \rC  ") == " A\n\n\tB \nC"


def test_pdf_extension_requires_a_pdf_signature(tmp_path: Path):
    path = tmp_path / "fake.pdf"
    path.write_bytes(b"plain text with a pdf extension")

    with pytest.raises(InvalidDocument, match="PDF signature"):
        validate_file_signature(path, "pdf")


def test_filename_is_reduced_to_a_safe_display_basename():
    assert sanitize_filename("..\\private\\Q1 report?.PDF") == "Q1 report_.PDF"


def test_settings_read_upload_limit_and_storage_paths_from_environment(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "3")
    monkeypatch.setenv("DOCUMENT_STORAGE_DIR", "custom-files")
    monkeypatch.setenv("DOCUMENT_DATABASE_PATH", "custom-files/index.sqlite3")
    get_settings.cache_clear()
    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()

    assert settings.max_upload_size_bytes == 3 * 1024 * 1024
    assert settings.document_storage_dir.name == "custom-files"
    assert settings.document_database_path.name == "index.sqlite3"


def _binary_stream(payload: bytes):
    return BytesIO(payload)
