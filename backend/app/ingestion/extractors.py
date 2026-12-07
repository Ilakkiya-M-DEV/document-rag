from pathlib import Path

import fitz

from app.ingestion.exceptions import EmptyDocument, InvalidDocument
from app.ingestion.models import ExtractedDocument, ExtractedPage
from app.ingestion.text_normalizer import normalize_text

PDF_SIGNATURE = b"%PDF-"
PDF_HEADER_BYTES = 1024


def validate_file_signature(path: Path, file_type: str) -> None:
    """Check that file bytes match the declared supported extension."""
    with path.open("rb") as file_handle:
        header = file_handle.read(PDF_HEADER_BYTES)

    contains_pdf_signature = PDF_SIGNATURE in header
    if file_type == "pdf" and not contains_pdf_signature:
        raise InvalidDocument("The file does not contain a valid PDF signature.")
    if file_type == "txt" and contains_pdf_signature:
        raise InvalidDocument("The file content does not match the TXT extension.")


def extract_pdf(path: Path) -> ExtractedDocument:
    """Extract normalized text from each PDF page, retaining one-based pages."""
    try:
        document = fitz.open(path)
    except (fitz.FileDataError, fitz.EmptyFileError, ValueError) as error:
        raise InvalidDocument("The PDF is corrupted or unreadable.") from error

    with document:
        if document.needs_pass:
            raise InvalidDocument("Password-protected PDFs are not supported.")

        page_count = len(document)
        pages = tuple(
            ExtractedPage(
                page_number=index + 1,
                extracted_text=normalize_text(page.get_text("text")),
            )
            for index, page in enumerate(document)
        )

    if not page_count or not any(page.extracted_text for page in pages):
        raise EmptyDocument("The PDF contains no extractable text.")

    return ExtractedDocument(pages=pages, page_count=page_count)


def extract_txt(path: Path) -> ExtractedDocument:
    """Decode a UTF-8 text file while retaining paragraph structure."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="strict")
    except UnicodeDecodeError as error:
        raise InvalidDocument("TXT files must use valid UTF-8 encoding.") from error
    except OSError as error:
        raise InvalidDocument("The TXT file is unreadable.") from error

    if "\x00" in text:
        raise InvalidDocument("The file contains binary data, not plain text.")

    normalized_text = normalize_text(text)
    if not normalized_text:
        raise EmptyDocument("The TXT file contains no readable text.")

    return ExtractedDocument(
        pages=(ExtractedPage(page_number=None, extracted_text=normalized_text),),
        page_count=None,
    )
