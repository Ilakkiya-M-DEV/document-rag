# Phase 06: Semantic Retrieval and Similarity Search

**Status: In Progress.** This phase exposes ranked source passages for a question against one selected document. The system returns source text with provenance and raw vector distances; it does not write answers.

## Concepts and data flow

Semantic retrieval embeds a natural-language query in the same vector space as stored chunks and asks the vector index for nearby vectors. This project reuses its cached, pinned Sentence Transformers model. It verifies model name, exact revision, vector dimension, and installed Sentence Transformers, Transformers, and Torch versions against the selected document's Chroma collection before comparing vectors.

```text
Question + selected document + top_k
  -> request validation
  -> existing cached embedding model and tokenizer
  -> exact embedding-space compatibility check
  -> Chroma query_embeddings with document_id filter
  -> ranked vector IDs and raw distances
  -> SQLite chunk lookup by chunk_id
  -> ordered source passages and stale-reference count
```

Chroma holds vectors and scalar source metadata. SQLite remains the authoritative chunk-text source. If a vector result refers to a missing SQLite chunk, that result is skipped and reported in `stale_references_skipped`. Chroma's distance is returned unchanged; it is not a similarity percentage and no cutoff is applied.

## API contract

`POST /api/documents/{document_id}/search`

Request:

```json
{"query":"How frequently should security awareness training be conducted?","top_k":5}
```

`query` must contain non-whitespace text, be no longer than 2,000 characters, and fit the loaded model's tokenizer limit. `top_k` is optional, defaults to `RETRIEVAL_DEFAULT_TOP_K` (5), and must be 1–20. The default is environment configurable; the maximum is fixed at 20.

Response includes query, document identity/name, embedding model/revision, collection, distance metric, requested top-K, actual resolved result count, stale vector count, and an ordered `results` array. Results include embedding/vector ID, chunk ID/index, source filename, page number/range, authoritative text, and raw distance. PDF page metadata is one-based; TXT has null page fields.

Example response:

```json
{
  "query": "How often is training required?",
  "document_id": "document-123",
  "document_filename": "security-policy.pdf",
  "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
  "model_revision": "<40-character-commit-sha>",
  "collection_name": "document_chunks_<embedding-space-hash>",
  "distance_metric": "cosine",
  "requested_top_k": 5,
  "result_count": 1,
  "stale_references_skipped": 0,
  "results": [{
    "embedding_id": "<vector-id>",
    "document_id": "document-123",
    "chunk_id": "chunk-456",
    "chunk_index": 2,
    "page_number": 3,
    "page_start": 3,
    "page_end": 3,
    "original_filename": "security-policy.pdf",
    "text": "Security awareness training is required annually.",
    "distance": 0.12
  }]
}
```

Errors: 404 document not found; 409 chunks or embeddings missing, or incompatible/multiple embedding spaces; 422 invalid request or query over the actual tokenizer limit; 503 model or vector storage unavailable. API errors do not expose stack traces or filesystem paths.

## Frontend

The Semantic retrieval panel lets a user select a document, enter a question, choose 1–20 results, and inspect ranked excerpts, source locations, model/revision, collection, and metric-labelled distance. Loading, empty, and error states are shown. It does not include chat history or answer generation.

## Evaluation fixture

Run from `backend/` with any permitted Python 3 installation:

```powershell
python -m scripts.evaluate_retrieval_fixture
```

The fixture is in `tests/fixtures/retrieval_evaluation.json`. It includes three labeled questions over four synthetic chunks, expected and actual IDs, and per-case metrics. Recorded mean Precision@K is 0.8333 and mean Recall@K is 1.0. The fixture verifies the deterministic cosine ranking/metric calculation only. Its vectors are manually assigned and it does not measure actual model or production Chroma retrieval quality.

## Tests and implementation

Backend tests cover query encoding and validation, finite/dimension checks, compatibility, document filtering, top-K, raw cosine distance ordering, SQLite source resolution, stale references, API errors, and a temporary persistent Chroma reopen-and-search integration test. Frontend tests cover JSON submission, document selection, loading/results/empty/error states, and top-K validation.

Run from `backend/`:

```powershell
pytest -q tests/test_embeddings.py tests/test_vector_store.py tests/test_retrieval.py tests/test_embeddings_api.py
python -m scripts.evaluate_retrieval_fixture
```

Run from `frontend/`:

```powershell
npx tsc -b --pretty false
npm test
npm run build
```

Runtime checks must be reported as blocked if Windows Application Control prevents Python from starting or if Node/esbuild cannot spawn. Do not infer passing runtime or persistent Chroma behavior from mocks or source inspection. The real model remains subject to the Phase 04.1 verification status.

## Acceptance checklist

- [x] Document-scoped retrieval endpoint and minimal UI are implemented.
- [x] Query vectors use the existing cached model with strict provenance compatibility.
- [x] Chroma search filters by document and returns ranked raw distances.
- [x] Source text and page metadata are resolved from SQLite; stale references are counted.
- [x] Synthetic retrieval metrics and deterministic tests are documented.
- [ ] Backend/frontend suites and persistent Chroma integration test execute successfully on an authorized development environment.
- [ ] Real embedding runtime verification is complete under Phase 04.1.

Phase 07 remains Not Started. No LLM, answer generation, chat, reranking, or hybrid search is part of this phase.
