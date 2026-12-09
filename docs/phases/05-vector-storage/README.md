# Phase 05: ChromaDB Integration

## Objective and scope

Persist Phase 04 embeddings using local persistent ChromaDB and support collection inspection and migration from JSON. Semantic similarity retrieval, query embeddings, chat, Ollama, and hosted services are out of scope.

ChromaDB is used because its official Python client supports local on-disk persistence and collection-level metadata/configuration, while accepting vectors produced by our existing model service. This gives Phase 05 a durable local vector store without starting a separate server or delegating embedding generation to the database.

## Implementation

- `chromadb==1.5.9` is pinned. One `PersistentClient` is cached per configured persistence path.
- The collection adapter supplies external embeddings explicitly and disables Chroma embedding functions. Chunk text remains authoritative in SQLite and is not copied to Chroma.
- A collection name is the configured prefix plus the first 16 hex characters of SHA-256 over canonical model name, revision, dimension, and three runtime library versions. Collection metadata stores the complete identity; HNSW configuration uses the configured distance metric.
- Generation upserts current vectors, then reconciles stale document records. IDs are stable and upsert makes retries repeatable. Inspection reports empty/ready/partial storage and removes records whose chunk IDs no longer exist.
- `POST /api/documents/{document_id}/embeddings/migrate` validates legacy JSON provenance and current chunk IDs, upserts compatible records, reports imported/skipped/failed counts, and retains the source JSON artifact.
- Document deletion snapshots and removes vectors, then restores them if a later local delete fails. Re-chunking removes vectors after the new SQLite chunk set is saved.
- `GET /api/embeddings/storage` reports collection metadata and counts. Per-document embedding inspection returns storage status, collection name, stored count, model/revision, dimension, and metric.

## Configuration

Set `CHROMA_PERSIST_DIRECTORY`, `CHROMA_COLLECTION_PREFIX`, and `CHROMA_DISTANCE_METRIC` in the backend environment. Defaults are `backend/data/chroma`, `document_chunks`, and `cosine`. `backend/data/` is ignored by Git.

## Verification

Backend tests use deterministic vectors and an in-memory fake Chroma client. An additional temporary-directory test exercises `PersistentClient` reopening without loading the real Sentence Transformers model. Run from `backend/`:

```powershell
pip install -r requirements.txt
pip install -r requirements-dev.txt
pytest -q tests/test_vector_store.py
pytest -q tests/test_embeddings.py tests/test_embeddings_api.py
```

Frontend checks from `frontend/`:

```powershell
npx tsc -b --pretty false
npm test
npm run build
```

Verification results are recorded in `IMPLEMENTATION_LOG.md`. Phase 04.1's real embedding smoke test remains environment-blocked; Phase 05 storage tests use fake vectors and do not claim real model inference.

## Limitations and recovery

SQLite and Chroma do not share a transaction. If generation or cleanup reports an error after a Chroma write, retry generation; stable IDs upsert current chunks and the reconciliation pass retries deletion. Inspection reports partial sets. Document deletion attempts a compensating restore if document/file deletion fails. Legacy JSON with missing revision or library provenance is skipped until re-generated. JSON artifacts are never removed by the migration action.

At the end of the Phase 05 milestone, no similarity-search API was present. Phase 06 now adds document-scoped search; see [Phase 06](../06-semantic-retrieval/README.md).
