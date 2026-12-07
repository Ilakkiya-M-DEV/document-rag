# Backend

## Responsibilities

The backend exposes the REST API. It accepts PDF and UTF-8 TXT documents, extracts text, and keeps originals and extracted page text locally. It can also generate inspectable chunks. Embeddings, vector storage, retrieval, and chat remain later phases.

## Stack and folders

- Python 3.10+ with FastAPI and Uvicorn.
- `app/main.py`: app construction, CORS, lifespan logs, and generic unexpected-error response.
- `app/core/config.py`: environment-driven app title, version, log level, and CORS origins.
- `app/core/logging_config.py`: JSON log formatting.
- `app/api/`: API routes, dependencies, and response schemas.
- `app/ingestion/`: upload staging, validation, extraction, normalization, and local storage.
- `app/services/document_service.py`: document lifecycle orchestration.
- `app/chunking/`: token approximation, boundary-aware splitting, chunk metadata, and SQLite persistence. See [chunking module](app/chunking/README.md).
- `app/schemas/`: validated response models.
- `requirements.txt`: runtime dependencies; `requirements-dev.txt`: test dependencies.

## API architecture

Route handlers validate HTTP input and call focused services. `GET /api/health` returns a status and message. `POST /api/documents/upload` accepts multipart field `file` and returns metadata with a stable ID (201). `GET /api/documents` and `GET /api/documents/{document_id}` return metadata only. `DELETE /api/documents/{document_id}` removes the original and registry row (204). `POST /api/documents/{document_id}/chunk` generates/replaces chunks (200); `GET /api/documents/{document_id}/chunks` retrieves the saved output (200). PDF text preserves one-based page boundaries; TXT accepts UTF-8 (optional BOM) and has no page number. Scanned PDFs are not OCR processed. Client errors use `{"detail":"..."}` without local paths or document content.

Chunk response example:

```json
{
  "document_id": "<document-id>",
  "chunking_status": "completed",
  "total_chunks": 1,
  "chunks": [{
    "chunk_id": "<stable-chunk-id>", "document_id": "<document-id>",
    "chunk_index": 0, "page_number": 1, "page_start": 1, "page_end": 2,
    "text": "Extracted passage", "token_count": 2,
    "original_filename": "report.pdf"
  }]
}
```

Missing documents return 404; no extracted text returns 400. PDF text preserves one-based page ranges; TXT has null page references. Scanned PDFs are not OCR processed. Client errors use `{"detail":"..."}` without local paths or document content.

Expected response (`200 OK`):

```json
{
  "status": "healthy",
  "message": "Document RAG backend is running"
}
```

## Configuration

Settings are read from `APP_TITLE`, `APP_VERSION`, `LOG_LEVEL`, `CORS_ALLOWED_ORIGINS`, `DOCUMENT_STORAGE_DIR`, `DOCUMENT_DATABASE_PATH`, `MAX_UPLOAD_SIZE_MB`, `CHUNK_SIZE_TOKENS`, and `CHUNK_OVERLAP_TOKENS`. Upload limit defaults to 10 MiB; chunking defaults to 500 approximate tokens with 100 overlap tokens. Relative storage paths resolve beneath `backend/`. Originals, extracted text, and generated chunks persist locally in files and SQLite; logs omit document content. Never commit `.env` files or document/model data.

## Commands

From `backend/` in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

For backend tests, install `requirements-dev.txt` in addition to runtime dependencies and run `pytest` from `backend/`:

```powershell
pip install -r requirements-dev.txt
pytest
```

Open `/docs` on the running server for FastAPI's generated API documentation. Unexpected server errors are logged as structured JSON and return a generic 500 response without internal details.
