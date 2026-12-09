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

## 2026-12-08 - Phase 04: Embedding Generation

**Status: Implementation complete; model-backed verification pending.**

### Implemented

- Added a cached Sentence Transformer loader with CPU default support and optional CUDA detection, configurable model/device/batch settings, and actual output-dimension validation.
- Added model-tokenizer length checks with special tokens and truncation disabled. Over-limit input reports the affected count and percentage and creates no partial or truncated embeddings.
- Added batched chunk embeddings, traceable metadata, deterministic IDs, and atomically replaced per-document JSON artifacts separate from uploaded files.
- Added generation/inspection APIs and a frontend view for status, count, model, dimension, associated chunk text, and an eight-number vector preview.
- Added mocked model, API, storage, truncation, and optional real-model smoke tests.

### Compatibility decision and verification

- The model repository configuration declares a 256-token maximum sequence and 384 hidden size. Runtime code validates both values from the loaded model. Sentence Transformers truncates inputs beyond its configured maximum; this service detects them before encoding.
- Reduced Phase 03's approximate defaults from 500/100 to 200/40, documented the impact, and added a default-configuration test. Existing documents must be re-chunked. The runtime tokenizer check, not the approximation, decides if a chunk fits.
- Phase 03 remains In Progress; its full test suite has not run. No local document database or Sentence Transformers/Torch installation exists in this environment, so actual per-document truncation percentage and real model dimension were not measured here. Windows App Control also blocked prior PyMuPDF and esbuild test setup. Re-run backend/frontend suites and the opt-in CPU model smoke test where the runtime and model download are allowed.

## 2026-12-08 - Phase 04.1: Embedding Verification and Hardening

**Status: Implementation complete; runtime and suite verification blocked on this host.**

### Implemented

- Pinned the default Sentence Transformers model to a 40-character Hugging Face commit SHA. Model revision and installed Sentence Transformers/Transformers/PyTorch versions now appear in embedding metadata and deterministic embedding IDs.
- Added a CPU verification command and strengthened the opt-in real-model smoke test to inspect tokenizer, sequence limit, dimension, pooling/normalization modules, vector finiteness/norm, repeated output, and over-limit rejection.
- Added an `EmbeddingArtifactStore` protocol, format-v2 JSON writes, format-v1 compatibility reads, vector-record validation, stale-chunk detection, regeneration recovery, atomic-replace failure coverage, and a document-delete compensating restore.
- Documented the planned Vercel, separately hosted FastAPI, PostgreSQL, ChromaDB, object storage, and local/hosted inference architecture without deploying or migrating any service.

### Verification and limitations

- The local backend virtual environment does not contain Sentence Transformers, Transformers, or Torch. The actual model verification command has not produced runtime results; no model dimension, tokenizer, normalization, norm, or inference pass is claimed.
- Windows App Control blocks the backend Python executable and Node/esbuild startup in this workspace. Backend unit/API tests and frontend test/build could not be executed here. Run the documented verification commands on a permitted machine.
- Phase 04 and Phase 04.1 remain In Progress until deterministic suites and real CPU model verification succeed. Phase 05 is tracked separately as In Progress.

## 2026-12-08 - Phase 05: ChromaDB Vector Storage

**Status: Implementation added; verification pending on this host.**

### Implemented

- Pinned `chromadb==1.5.9` and added environment settings for local persistence directory, collection prefix, and cosine/l2/ip distance metric.
- Added a `VectorStore` protocol and a persistent Chroma adapter using a single cached `PersistentClient`. Collections use deterministic provenance hashes and validate model name, revision, dimension, runtime library versions, and configured index metric.
- Connected embedding generation and inspection to Chroma with explicit external vectors, scalar metadata, no chunk-text copies, document-scoped upsert/reconciliation, inspection previews, deletion, counts, and collection statistics.
- Added per-document legacy JSON migration with strict provenance and chunk validation, import/skip/failure reports, and source artifact retention.
- Updated document delete and re-chunk lifecycle handling, frontend storage inspection/migration reporting, phase documentation, and the phase tracker. No similarity search, query embedding, chat, or LLM behavior was added.

### Verification and limitations

- Deterministic fake-vector adapter, migration, API, and UI tests were added or updated. The real Chroma persistence test uses a temporary directory and does not require Sentence Transformers inference.
- `frontend`: `npx tsc -b --pretty false` passed (exit 0). `npm test` failed during Vitest/Vite configuration startup with `Error: spawn EPERM` from esbuild; tests did not execute. `npm run build` failed at Vite configuration startup with the same `spawn EPERM` restriction; TypeScript compilation in that script completed first.
- `backend`: `.venv\\Scripts\\python.exe -m pytest -q tests/test_vector_store.py tests/test_embeddings.py tests/test_embeddings_api.py` did not start because Windows Application Control blocked `backend/.venv/Scripts/python.exe`. The backend suites, including the real Chroma persistence test, were not executed; Chroma installation/runtime availability is therefore unverified.
- `git diff --check` passed (exit 0). No lint script is configured in the frontend package. Real Sentence Transformers model verification remains unverified as recorded under Phase 04.1.
- Phase 04.1 real model verification remains unverified. Phase 06 remains Not Started.

## 2026-12-09 - Phase 06: Semantic Retrieval and Similarity Search

**Status: Implementation added; runtime suite verification remains environment-blocked.**

### Implemented

- Added query embedding to the existing `EmbeddingService`; it uses the cached pinned model, the same tokenizer and device settings, disables truncation/normalization, and validates model sequence length, vector dimension, and finite output.
- Extended the `VectorStore` protocol and Chroma adapter with document embedding-space discovery and explicit-vector nearest-neighbor search. Searches use the document metadata filter, the identity-matched collection, its stored distance metric, and Chroma's ranked raw distances.
- Added `POST /api/documents/{document_id}/search` with whitespace/length/top-K validation, missing document/chunk/vector handling, exact model/revision/dimension/library compatibility checks, and safe storage/model errors.
- Resolved returned chunk IDs against SQLite and returned source text, filename, chunk index/page metadata, vector ID, raw distance, and stale-reference count without copying text into Chroma.
- Added a document selector, query form, top-K control, loading/error/empty/result states, and ranked source passage cards to the frontend.
- Added deterministic adapter/service/API/frontend tests and a synthetic cosine ranking fixture with a standard-library evaluator. No answer generation, Ollama, reranking, or hybrid retrieval was introduced.

### Verification and limitations

- Passed: `npx tsc -b --pretty false` (exit 0).
- Passed: CPython 3.11.18 AST syntax parse for 69 Python files (no application modules executed).
- Passed: `python -m scripts.evaluate_retrieval_fixture` using the approved base CPython. Three synthetic cases returned the recorded IDs; mean Precision@K was 0.8333 and mean Recall@K was 1.0. These hand-authored vectors do not measure the actual embedding model's retrieval quality.
- Blocked: `backend/.venv/Scripts/python.exe -m pytest -q tests/test_embeddings.py tests/test_vector_store.py tests/test_retrieval.py tests/test_embeddings_api.py` by Windows Application Control. The approved base CPython has no `pytest`; dependencies were not installed into it. The temporary persistent Chroma integration test and API/service tests therefore did not run.
- Blocked: `npm test` and `npm run build` at Vite/esbuild config startup with `spawn EPERM`; test cases and bundling did not execute. The standalone TypeScript project check did pass. No frontend lint script is configured.
- Phase 04.1 real Sentence Transformers inference remains unverified. No production Chroma query/persistence behavior is claimed as runtime-tested in this environment.
- Phase 06 is In Progress pending backend/frontend runtime suite execution and the persistent Chroma integration test on a permitted, dependency-complete environment. Phase 07 remains Not Started.
