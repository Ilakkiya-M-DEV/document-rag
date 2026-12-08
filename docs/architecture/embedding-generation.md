# Embedding generation architecture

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

Routes stay thin. Model construction lives in `backend/app/embeddings/model_loader.py`, validation and `encode()` in `service.py`, workflow coordination in `generation_service.py`, and local serialization in `storage.py`. The model loader caches instances by model name and device under a lock. `EMBEDDING_DEVICE=auto` chooses CUDA when Torch reports it available and otherwise CPU; setting `cpu` forces CPU.

## Model and sequence policy

The configured initial model is `sentence-transformers/all-MiniLM-L6-v2`. Its repository configuration declares sequence length 256 and hidden size 384 ([model sequence config](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/blob/main/sentence_bert_config.json), [transformer config](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/blob/main/config.json)). At runtime, the service reads `model.max_seq_length` and `model.get_sentence_embedding_dimension()`; it does not assume those values. Sentence Transformers documents that input longer than `max_seq_length` is truncated ([encode behavior](https://www.sbert.net/docs/sentence_transformer/usage/computing_embeddings.html)).

Before calling `encode`, each chunk is passed through the loaded model tokenizer with special tokens enabled and truncation disabled. The measured length includes the special tokens and is compared with the model's actual maximum. If any chunk is over limit, the request returns HTTP 422 with the over-limit count and percentage; it generates no partial vectors. Users should reduce `CHUNK_SIZE_TOKENS`, then re-chunk the document. The Phase 03 approximation has a new default of 200/40 to create headroom, but the actual-tokenizer check is the guarantee.

## Embedding records and artifacts

One JSON file per document is stored under the configured `EMBEDDING_STORAGE_DIR` (default `backend/data/embeddings/`), separate from uploaded originals. A temporary file is flushed and atomically renamed over the document's prior artifact. Repeating generation replaces the same artifact; stable embedding IDs derive from document ID, chunk ID, and model name.

Each JSON record retains embedding/chunk/document IDs, chunk order, page number/range, original filename, model name, actual embedding dimension, model-tokenizer length, generated time, and the float vector. The list API omits full vectors. The individual inspection endpoint exposes only the first eight values by default. Re-chunking invalidates the prior artifact to prevent stale vectors from appearing associated with new chunks. Deleting a document also removes its embedding artifact.

## API

- `POST /api/documents/{document_id}/embeddings`: embed all saved chunks or return a clear error if chunks are missing/model input exceeds the model limit.
- `GET /api/documents/{document_id}/embeddings`: return batch summary and per-embedding metadata without vectors.
- `GET /api/documents/{document_id}/embeddings/{embedding_id}`: return associated chunk text, metadata, and an eight-value vector preview.

An embedding batch summary contains document ID, processed chunk count, embedding count, model, actual vector dimension, model sequence limit, truncation count, and status. An empty inspection reports `not_started`; model dimension and limit remain null until generation has run.

## Tests and boundaries

Mock-model tests cover input validation, dimension and finite-value checks, batch calls, metadata, tokenizer limits, load reuse, sanitized failures, and artifact replacement. API tests cover missing documents/chunks, traceability, and preview size. `RUN_REAL_EMBEDDING_TEST=1` enables a separate CPU model smoke test and may download model files on first use.

This phase does not add a vector database, query embeddings, similarity search, or answer generation. Phase 05 may replace the JSON artifact store while continuing to use the embedding service's record contract.
