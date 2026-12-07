# Implementation log

## 2026-12-07 - Phase 01, Task 01: Project Foundation

**Status: Completed**

### Implemented

- Organized the frontend API layer into a shared JSON client, API base URL configuration, and endpoint-specific health service.
- Added UI/service tests for rendering, loading, connection success, network failure, unsuccessful HTTP status, and malformed health data.
- Split the FastAPI health endpoint into an API router and a Pydantic response schema.
- Added environment-driven app metadata, log level, and comma-separated CORS origins.
- Added JSON structured application logs and a generic exception response that does not expose internal error details.
- Added backend tests and opt-in live frontend tests for a running and stopped backend.

### API

`GET /api/health` has no request body and returns HTTP 200:

```json
{
  "status": "healthy",
  "message": "Document RAG backend is running"
}
```

FastAPI's `/docs` page provides OpenAPI documentation. Local CORS defaults allow `http://localhost:5173` and `http://127.0.0.1:5173`.

### Configuration decisions

- Frontend API base URL: `VITE_API_BASE_URL`, default `http://localhost:8000`.
- Backend settings: `APP_TITLE`, `APP_VERSION`, `LOG_LEVEL`, and `CORS_ALLOWED_ORIGINS`.
- Backend settings and JSON logging use the Python standard library rather than adding runtime dependencies.
- Runtime requirements remain FastAPI and Uvicorn. Test-only dependencies are in `backend/requirements-dev.txt` and frontend development dependencies.

### Verification

- `npm run build`: passed.
- `npm test`: 8 frontend unit tests passed; two live integration cases are skipped by default.
- Live frontend health integration with FastAPI running: passed (9 passed, one opposite-mode case skipped).
- Live frontend health integration with FastAPI stopped: passed (9 passed, one opposite-mode case skipped).
- Backend `pytest`: 5 tests passed for response body/status, CORS, environment settings, safe exception output, and JSON logging (one upstream TestClient deprecation warning).
- Live `GET /api/health`: HTTP 200 with the exact expected JSON.
- CORS preflight from the Vite origin: HTTP 200 with the expected `Access-Control-Allow-Origin` value.
- Headless Chrome rendered the Connected state; no console errors appeared during the render.
- `npm audit`: zero vulnerabilities.

### Environment note

Python 3.11.18 was available through the existing `uv`-managed interpreter. Machine application control blocked running the copied virtual-environment interpreter directly, so tests and Uvicorn used that managed interpreter with packages in `backend/.venv/Lib/site-packages`. The documented setup commands remain the standard virtual-environment workflow for a normal Python installation.

No document upload, extraction, chunking, embeddings, vector storage, retrieval, or LLM functionality was added.

## 2026-12-07 - Phase 02, Task 02: Document Ingestion and Text Extraction

**Status: Implementation complete; verification blocked by host policy.**

### Implemented

- Added bounded streaming upload staging, PDF/TXT type checks, UTF-8 TXT decoding, PyMuPDF page extraction, conservative whitespace normalization, and explicit errors for invalid, empty, encrypted, and oversized files.
- Added UUID-named original-file storage and a SQLite document registry with extracted page text. Delete removes the original and cascades to extracted text; records persist across restarts.
- Added upload, list, detail, and delete endpoints plus metadata-only frontend upload/list/delete controls.
- Added unit and API tests for extraction, validation, persistence, error cases, and lifecycle behavior.

### Decisions and limitations

- SQLite keeps the phase's durable metadata registry simple and does not introduce a vector database. Upload limit defaults to 10 MiB and is configurable. No OCR, chunking, embeddings, retrieval, or chat was added.
- Phase status remains In Progress until tests can run. The host's App Control policy blocked PyMuPDF's `_mupdf` native module and Node/esbuild process startup (`spawn EPERM`). Therefore no Phase 02 test result is claimed. Rerun `pytest` in `backend/` and `npm test` plus `npm run build` in `frontend/` on a host permitting these tools.

## 2026-12-07 - Phase 03, Task 03: Text Chunking and Document Segmentation

**Status: Implementation complete; verification pending.**

### Implemented

- Added a configurable deterministic splitter that prefers paragraphs, then sentence boundaries, then token boundaries; applies token overlap and preserves source tokens.
- Added SQLite chunk/status persistence, stable chunk IDs, and page ranges across multi-page PDFs.
- Added chunk generation and inspection API endpoints and a frontend selection/generation/inspection interface.
- Added unit, service, API, and frontend tests for boundaries, overlap, metadata, empty input, multi-page traceability, and repeated chunking.

### Decisions and verification

- Token count is a documented standard-library approximation (Unicode word runs plus individual punctuation), with defaults of 500 and overlap 100. It adds no package dependency and may differ from the future embedding model tokenizer.
- Phase 03 remains In Progress pending executable test suites. Windows App Control previously blocked native PyMuPDF and Node/esbuild process startup. Rerun the test suites in a permitted environment.
