import fitz
from fastapi.testclient import TestClient

from app.services.document_service import DocumentService

from conftest import make_pdf


def test_upload_txt_returns_metadata_without_raw_text(api_client: TestClient):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"Project notes", "text/plain")},
    )

    assert response.status_code == 201
    assert response.json()["original_filename"] == "notes.txt"
    assert response.json()["file_type"] == "txt"
    assert response.json()["processing_status"] == "completed"
    assert "extracted_text" not in response.json()


def test_upload_pdf_metadata_and_page_count(api_client: TestClient):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("annual.pdf", make_pdf("Page one", "Page two"), "application/pdf")},
    )

    assert response.status_code == 201
    assert response.json()["page_count"] == 2
    assert response.json()["extraction_status"] == "completed"


def test_upload_sanitizes_path_and_unique_storage_name(
    api_client: TestClient,
    document_service: DocumentService,
):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("..\\secret\\report.txt", b"private text", "text/plain")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["original_filename"] == "report.txt"
    document_id = body["document_id"]
    assert document_service.repository.get_document(document_id).stored_filename == (
        f"{document_id}.txt"
    )
    assert (document_service.storage.storage_dir / f"{document_id}.txt").is_file()


def test_repeated_original_filename_does_not_overwrite(api_client: TestClient):
    first = api_client.post(
        "/api/documents/upload",
        files={"file": ("same.txt", b"first", "text/plain")},
    )
    second = api_client.post(
        "/api/documents/upload",
        files={"file": ("same.txt", b"second", "text/plain")},
    )

    assert first.status_code == second.status_code == 201
    assert first.json()["document_id"] != second.json()["document_id"]


def test_unsupported_extension_is_rejected(api_client: TestClient):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("image.csv", b"a,b", "text/csv")},
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "Only PDF and TXT files are supported."


def test_pdf_extension_with_incorrect_content_is_rejected(api_client: TestClient):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
    )

    assert response.status_code == 422
    assert "PDF signature" in response.json()["detail"]


def test_empty_upload_is_rejected(api_client: TestClient):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("empty.txt", b"", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "The uploaded file is empty."


def test_oversized_upload_is_rejected(api_client: TestClient):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("large.txt", b"x" * (1024 * 1024 + 1), "text/plain")},
    )

    assert response.status_code == 413
    assert "upload limit" in response.json()["detail"]


def test_corrupted_pdf_is_rejected_without_storage(api_client: TestClient, document_service):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("broken.pdf", b"%PDF-1.7\nbroken file body", "application/pdf")},
    )

    assert response.status_code == 422
    assert "corrupted or unreadable" in response.json()["detail"]
    assert document_service.list_documents() == []
    assert not list(document_service.storage.storage_dir.glob("*.pdf"))


def test_password_protected_pdf_is_rejected(api_client: TestClient):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("locked.pdf", make_pdf("Secret text", password="secret"), "application/pdf")},
    )

    assert response.status_code == 422
    assert "Password-protected" in response.json()["detail"]


def test_txt_decoding_failure_is_rejected(api_client: TestClient):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("invalid.txt", b"bad-utf8-\xff", "text/plain")},
    )

    assert response.status_code == 422
    assert "UTF-8" in response.json()["detail"]


def test_list_and_details_return_metadata_only(api_client: TestClient):
    uploaded = api_client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"not returned by the metadata API", "text/plain")},
    ).json()

    listing = api_client.get("/api/documents")
    details = api_client.get(f"/api/documents/{uploaded['document_id']}")

    assert listing.status_code == details.status_code == 200
    assert listing.json() == [uploaded]
    assert details.json() == uploaded
    assert "extracted_text" not in details.json()


def test_delete_removes_file_metadata_and_extracted_pages(
    api_client: TestClient,
    document_service: DocumentService,
):
    uploaded = api_client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"delete this text", "text/plain")},
    ).json()
    document_id = uploaded["document_id"]
    stored_path = document_service.storage.storage_dir / f"{document_id}.txt"
    assert stored_path.is_file()

    deleted = api_client.delete(f"/api/documents/{document_id}")

    assert deleted.status_code == 204
    assert not stored_path.exists()
    assert document_service.repository.get_document(document_id) is None
    assert document_service.repository.get_extracted_pages(document_id) == []


def test_document_and_page_metadata_persist_after_service_restart(
    api_client: TestClient,
    document_service: DocumentService,
):
    uploaded = api_client.post(
        "/api/documents/upload",
        files={"file": ("persist.txt", b"survives restart", "text/plain")},
    ).json()
    restarted_service = DocumentService(
        storage_dir=document_service.storage.storage_dir,
        database_path=document_service.repository.database_path,
        max_upload_size_bytes=document_service.max_upload_size_bytes,
    )

    persisted = restarted_service.get_document(uploaded["document_id"])
    pages = restarted_service.get_extracted_pages(uploaded["document_id"])

    assert persisted.original_filename == "persist.txt"
    assert pages[0].extracted_text == "survives restart"
    assert restarted_service.storage.file_exists(persisted.stored_filename)


def test_not_found_detail_and_delete_responses(api_client: TestClient):
    document_id = "missing-document"

    assert api_client.get(f"/api/documents/{document_id}").status_code == 404
    assert api_client.delete(f"/api/documents/{document_id}").status_code == 404


def test_upload_cors_preflight_allows_post(api_client: TestClient):
    response = api_client.options(
        "/api/documents/upload",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_uploaded_document_can_be_opened_by_pymupdf(
    api_client: TestClient,
    document_service: DocumentService,
):
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("source.pdf", make_pdf("Readable original"), "application/pdf")},
    )
    record = document_service.get_document(response.json()["document_id"])
    path = document_service.storage.storage_dir / record.stored_filename

    with fitz.open(path) as stored_pdf:
        assert "Readable original" in stored_pdf[0].get_text()


def test_orphaned_file_is_removed_when_registry_insert_fails(
    api_client: TestClient,
    document_service: DocumentService,
    monkeypatch,
):
    def fail_insert(*_args, **_kwargs):
        import sqlite3

        raise sqlite3.OperationalError("simulated registry failure")

    monkeypatch.setattr(document_service.repository, "create_document", fail_insert)
    response = api_client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"temporary", "text/plain")},
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "Document metadata could not be saved."}
    assert document_service.list_documents() == []
    assert not list(document_service.storage.storage_dir.glob("*.txt"))


def test_chunk_endpoint_persists_and_replaces_chunks_deterministically(
    api_client: TestClient,
):
    uploaded = api_client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"alpha beta gamma delta epsilon zeta", "text/plain")},
    ).json()
    endpoint = f"/api/documents/{uploaded['document_id']}"

    first = api_client.post(f"{endpoint}/chunk")
    second = api_client.post(f"{endpoint}/chunk")
    listed = api_client.get(f"{endpoint}/chunks")

    assert first.status_code == second.status_code == listed.status_code == 200
    assert first.json()["chunking_status"] == "completed"
    assert first.json()["chunks"] == second.json()["chunks"]
    assert listed.json() == first.json()
    assert first.json()["total_chunks"] == len(first.json()["chunks"])
    assert all(chunk["original_filename"] == "notes.txt" for chunk in first.json()["chunks"])
    assert all(chunk["token_count"] <= 4 for chunk in first.json()["chunks"])


def test_chunks_keep_page_ranges_when_chunk_spans_pdf_pages(api_client: TestClient):
    uploaded = api_client.post(
        "/api/documents/upload",
        files={"file": ("report.pdf", make_pdf("one two", "three four five six"), "application/pdf")},
    ).json()

    response = api_client.post(f"/api/documents/{uploaded['document_id']}/chunk")

    assert response.status_code == 200
    assert any(
        chunk["page_start"] == 1 and chunk["page_end"] == 2
        for chunk in response.json()["chunks"]
    )


def test_chunk_routes_return_not_found_for_missing_document(api_client: TestClient):
    assert api_client.post("/api/documents/missing/chunk").status_code == 404
    assert api_client.get("/api/documents/missing/chunks").status_code == 404
