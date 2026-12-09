# Embedding generation architecture

**Current Phase 05 note:** generated vectors are now persisted through `VectorStore` into local ChromaDB. The original JSON-artifact workflow below describes Phase 04 and remains relevant only for importing existing artifacts. See [vector storage architecture](vector-storage.md).

## Data flow

```text
Uploaded PDF/TXT
       │ Phase 02 extraction
       ▼
SQLite extracted pages
       │ Phase 03 splitting
       ▼
SQLite document_chunks
       │ POST /api/documents/{id}/embeddings
       ▼
EmbeddingGenerationService
       ├── reads document and ordered chunks
       ├── gets the cached SentenceTransformer model
       ├── measures each chunk with the model tokenizer, including special tokens
       ├── rejects the whole request before encode if any chunk exceeds model.max_seq_length
       ├── batches model.encode calls and validates count, dimension, and finite values
       └── atomically replaces one JSON artifact for the document
```

Routes stay thin. Model construction lives in `backend/app/embeddings/model_loader.py`, validation and `encode()` in `service.py`, workflow coordination in `generation_service.py`, and local serialization in `storage.py`. The loader caches instances by model name, immutable revision, and device under a lock. `EMBEDDING_DEVICE=auto` chooses CUDA when Torch reports it available and otherwise CPU; setting `cpu` forces CPU.

## Model and sequence policy

The default model is `sentence-transformers/all-MiniLM-L6-v2` at revision `5641a7880f40ebf4035d05e60c5f9b7a9c272c84`; set `EMBEDDING_MODEL_NAME` and `EMBEDDING_MODEL_REVISION` to select another model and immutable commit. The model repository files at that revision describe a 256-token sequence limit and 384-wide output; these are expectations until the opt-in runtime verifier succeeds. At runtime, the service reads `model.max_seq_length` and `model.get_sentence_embedding_dimension()`. The verifier reports tokenizer class, module types, pooling modes, package versions, finite values, repeat equality, and L2 norm. `encode()` is called with `normalize_embeddings=False`; this disables encode's optional post-normalization, while a model's own Normalize module can still normalize outputs. Sentence Transformers documents that inputs longer than `max_seq_length` are truncated ([encode behavior](https://www.sbert.net/examples/sentence_transformer/applications/computing-embeddings/README.html)).

Before calling `encode`, each chunk is passed through the loaded model tokenizer with special tokens enabled and truncation disabled. The measured length includes the special tokens and is compared with the model's actual maximum. If any chunk is over limit, the request returns HTTP 422 with the over-limit count and percentage; it generates no partial vectors. Users should reduce `CHUNK_SIZE_TOKENS`, then re-chunk the document. The Phase 03 approximation has a default of 200/40 to create headroom, but the actual-tokenizer check is the guarantee. The deterministic chunker does not use the model tokenizer.

## Embedding records and artifacts

One JSON file per document is stored under the configured `EMBEDDING_STORAGE_DIR` (default `backend/data/embeddings/`), separate from uploaded originals. A temporary file is flushed and atomically renamed over the document's prior artifact. Repeating generation replaces the same artifact; stable embedding IDs derive from document ID, chunk ID, model name, model revision, and Sentence Transformers/Transformers versions. Repeated calls still perform inference; replacement is state-idempotent, not a compute cache.

Each JSON record retains embedding/chunk/document IDs, chunk order, page number/range, original filename, model name/revision, runtime Sentence Transformers/Transformers/PyTorch versions, actual embedding dimension, model-tokenizer length, generated time, and the float vector. Format-v1 records remain readable with unknown provenance; regenerate these before indexing. The list API omits full vectors. The individual inspection endpoint exposes only the first eight values by default. Metadata/detail inspection compares artifact chunk IDs with the current saved chunks and removes stale artifacts before returning vectors. Re-chunking invalidates the prior artifact. Document deletion uses a compensating restore if the document delete fails after artifact removal. JSON and SQLite are still separate stores and cannot be committed atomically.

## API

- `POST /api/documents/{document_id}/embeddings`: embed all saved chunks or return a clear error if chunks are missing/model input exceeds the model limit.
- `GET /api/documents/{document_id}/embeddings`: return batch summary and per-embedding metadata without vectors.
- `GET /api/documents/{document_id}/embeddings/{embedding_id}`: return associated chunk text, metadata, and an eight-value vector preview.

An embedding batch summary contains document ID, processed chunk count, embedding count, model, actual vector dimension, model sequence limit, truncation count, and status. An empty inspection reports `not_started`; model dimension and limit remain null until generation has run.

## Tests and boundaries

Mock-model tests cover input validation, dimension and finite-value checks, batch calls, metadata, tokenizer limits, load reuse, sanitized failures, and artifact replacement. API tests cover missing documents/chunks, traceability, and preview size. `RUN_REAL_EMBEDDING_TEST=1` enables a separate CPU model smoke test and may download model files on first use.

Generation writes embeddings to the `VectorStore` protocol through `ChromaVectorStore`; the earlier `EmbeddingArtifactStore` remains the JSON migration source. Phase 05 stores local vectors, but adds no query embeddings, similarity search, or answer generation. See [vector storage architecture](vector-storage.md) and [planned deployment architecture](deployment.md).
