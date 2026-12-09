# Semantic retrieval architecture

Phase 06 retrieves ranked source passages for one selected document. It does not generate an answer.

## Request flow

1. `POST /api/documents/{document_id}/search` validates a nonblank query (at most 2,000 characters) and optional `top_k` (1–20).
2. The retrieval service loads the document and its saved SQLite chunks, then discovers the embedding-space provenance recorded on that document's Chroma collection.
3. The configured Sentence Transformers service loads through the same cached model loader used by Phase 04. Model name, immutable revision, dimension, and Sentence Transformers/Transformers/Torch versions must all match. There is no fallback model.
4. The model tokenizer checks the query against the loaded sequence limit. Query inference disables normalization, just like chunk embedding, and validates output dimension and finite values.
5. The vector-store adapter uses explicit `query_embeddings`, selects the collection by full embedding-space identity, filters Chroma metadata by `document_id`, and requests the nearest `top_k` records. It returns the configured metric's raw distances in Chroma rank order.
6. Result chunk IDs resolve against SQLite. SQLite text, filename, chunk index, and page range populate the response. Chroma stores metadata and vectors, never chunk text. Missing or mismatched SQLite references are skipped and counted.

## API

`POST /api/documents/{document_id}/search`

```json
{
  "query": "How frequently should security awareness training be conducted?",
  "top_k": 5
}
```

Example response:

```json
{
  "query": "How frequently should security awareness training be conducted?",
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

`top_k` may be omitted; `RETRIEVAL_DEFAULT_TOP_K` defaults to 5. The maximum is 20. The response includes the original query, document filename and ID, model/revision, collection, metric, requested top-K, result count, stale-reference count, and ordered passages. Each passage has vector ID, chunk ID/index, filename, page metadata, authoritative text, and raw distance. For TXT, page values are null.

Typical errors are 404 for an unknown document, 409 when chunks/vectors are not ready or embedding spaces conflict, 422 for invalid query/top-K or a model token-limit violation, and 503 for unavailable model/vector storage. A raw cosine distance is a distance value, not a percentage or calibrated relevance score. Lower values rank closer under the configured metric; no arbitrary relevance threshold is applied.

## Consistency and limits

SQLite remains authoritative for text. If Chroma returns a chunk ID absent from SQLite, retrieval omits that passage and increments `stale_references_skipped`; it does not fabricate partial source metadata. Search returns at most `top_k` vector hits before stale references are removed, so the final source count can be lower. Vector search is document-scoped and does not search across the full library.

The evaluation fixture uses hand-authored vectors and labels to verify cosine ranking and Precision@K/Recall@K calculations. It is not a model-quality benchmark and does not validate semantic quality of the pinned Sentence Transformer model. Runtime model inference and persistent Chroma integration must be verified on a host that permits Python execution.
