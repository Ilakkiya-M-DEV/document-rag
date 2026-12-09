# Backend

## Responsibilities

The backend exposes the REST API. It accepts PDF and UTF-8 TXT documents, extracts text, generates inspectable chunks, creates Sentence Transformer embeddings, persists externally generated vectors in local ChromaDB, and retrieves ranked source passages for a selected document. Chat and answer generation remain later phases.

## Stack and folders

- Python 3.10+ with FastAPI and Uvicorn.
- `app/main.py`: app construction, CORS, lifespan logs, and generic unexpected-error response.
- `app/core/config.py`: environment-driven app title, version, log level, and CORS origins.
- `app/core/logging_config.py`: JSON log formatting.
- `app/api/`: API routes, dependencies, and response schemas.
- `app/ingestion/`: upload staging, validation, extraction, normalization, and local storage.
- `app/services/document_service.py`: document lifecycle orchestration.
- `app/chunking/`: token approximation, boundary-aware splitting, chunk metadata, and SQLite persistence. See [chunking module](app/chunking/README.md).
- `app/embeddings/`: model lifecycle, tokenizer-limit checks, batch encoding, and provenance metadata.
- `app/vector_store/`: `VectorStore` protocol, Chroma collection compatibility, persistent vector operations, and JSON migration.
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

`POST /api/documents/{document_id}/embeddings` generates vectors for saved chunks and stores them in Chroma, returning model provenance and storage status. `GET /api/documents/{document_id}/embeddings` returns summary, record metadata, and storage collection status without full vectors. `GET /api/documents/{document_id}/embeddings/{embedding_id}` returns the associated SQLite chunk text and metadata with an eight-value vector preview. `GET /api/embeddings/storage` returns collection names, model compatibility metadata, distance metrics, and counts. `POST /api/documents/{document_id}/embeddings/migrate` imports compatible existing JSON records and reports imported, skipped, and failed counts; the source JSON is retained. If chunks exceed the model's actual tokenizer limit, generation returns `422` and does not persist partial or truncated vectors. Re-chunking and deletion remove obsolete Chroma records; if a cross-store operation fails, retry generation and inspect the reported partial status.

`POST /api/documents/{document_id}/search` accepts `{"query":"...","top_k":5}` and returns ranked source excerpts with the actual Chroma distance. The configured model name, pinned revision, dimension, and runtime library versions must match the document's stored vectors. Query length is limited to 2,000 characters and the loaded model's tokenizer sequence limit. `top_k` defaults to `RETRIEVAL_DEFAULT_TOP_K` (5) and is limited to 1–20. Passage text and page metadata are resolved from SQLite; stale vector references are skipped and counted. Raw distance is not a similarity percentage. The endpoint does not generate an answer. See [semantic retrieval architecture](../docs/architecture/semantic-retrieval.md).

Expected response (`200 OK`):

```json
{
  "status": "healthy",
  "message": "Document RAG backend is running"
}
```

## Configuration

Settings are read from `APP_TITLE`, `APP_VERSION`, `LOG_LEVEL`, `CORS_ALLOWED_ORIGINS`, `DOCUMENT_STORAGE_DIR`, `DOCUMENT_DATABASE_PATH`, `MAX_UPLOAD_SIZE_MB`, `CHUNK_SIZE_TOKENS`, `CHUNK_OVERLAP_TOKENS`, `EMBEDDING_MODEL_NAME`, `EMBEDDING_MODEL_REVISION`, `EMBEDDING_DEVICE`, `EMBEDDING_BATCH_SIZE`, `EMBEDDING_STORAGE_DIR`, `CHROMA_PERSIST_DIRECTORY`, `CHROMA_COLLECTION_PREFIX`, `CHROMA_DISTANCE_METRIC`, and `RETRIEVAL_DEFAULT_TOP_K`. Chroma defaults to `backend/data/chroma`, `document_chunks`, and `cosine` (allowed metrics: cosine, l2, ip). Retrieval defaults to top 5 and accepts at most 20. The default model is `sentence-transformers/all-MiniLM-L6-v2`, pinned to commit `5641a7880f40ebf4035d05e60c5f9b7a9c272c84`; overrides must be a 40-character commit SHA. Device selection is `auto` (CUDA if detected, otherwise CPU), batch size is 32, and legacy JSON artifacts are under `backend/data/embeddings/`. Installing `requirements.txt` installs Sentence Transformers, PyTorch, and pinned `chromadb==1.5.9`; the first embedding request downloads the pinned model into the Hugging Face cache and requires network access. Relative paths resolve beneath `backend/`. Original documents, SQLite data, JSON migration artifacts, Chroma persistence, and model files remain local. Never commit `.env` files or generated data.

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

For actual model verification on CPU, from `backend/` after installing runtime requirements and allowing the pinned model download:

```powershell
$env:EMBEDDING_DEVICE = "cpu"
$env:RUN_REAL_EMBEDDING_TEST = "1"
pytest -q tests/test_real_embedding_smoke.py
python -m scripts.verify_embedding_model
```

The command prints loaded package versions, model revision, tokenizer class, sequence limit, dimension, module/pooling details, vector finiteness and L2 norm, repeat-generation equality, and over-limit rejection.

Open `/docs` on the running server for FastAPI's generated API documentation. Unexpected server errors are logged as structured JSON and return a generic 500 response without internal details.
