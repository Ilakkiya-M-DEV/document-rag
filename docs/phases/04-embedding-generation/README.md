# Phase 04: Embedding Generation

## 1. Objective

Convert persisted document chunks into dense numerical vectors using Sentence Transformers and the initial `all-MiniLM-L6-v2` model. User-query embeddings are deferred until retrieval is approved.

## 2. Problem being solved

Semantic retrieval requires a numerical representation that places related text and questions near one another in vector space.

## 3. Technical concepts to understand

Dense embeddings, vector dimensions, model loading, inference, normalization, batching, CPU/memory constraints, model caching, and embedding-space compatibility.

## 4. Implementation requirements

Keep model selection/configuration centralized and explicit. Create a focused embedding service for chunks, validate dimensions and empty input, and avoid reloading the model for each request. Persist generated vector artifacts locally in a documented replaceable format; do not add a vector database.

## 5. Expected input and output

Input: ordered extracted chunks with source metadata. Output: one finite numeric vector per chunk with the original chunk/document/page relationship retained.

## 6. Components involved

Backend embedding module, model configuration, chunk-generation API, local artifact store, embedding inspection APIs, and minimal frontend preview.

## 7. Dependencies

Sentence Transformers and its PyTorch runtime; initial model `sentence-transformers/all-MiniLM-L6-v2`. First run downloads model files to the user cache. CPU execution is supported; CUDA is detected when available.

## 8. Testing strategy

Unit-test input validation, batching, metadata, failures, persistence, and truncation protection with a stubbed model. Keep the local model smoke check opt-in; routine tests must not download the model.

## 9. Acceptance criteria

Configured model produces one valid, consistent vector per chunk; model lifecycle is reused; over-limit chunks are detected before `encode()` and never silently truncated; artifacts persist outside source documents; no vector database or retrieval is added.

## 10. Completion checklist

- [x] Model config and lifecycle documented.
- [x] Chunk embedding path implemented; query embedding deferred to retrieval scope.
- [ ] Deterministic stub and API tests pass; optional real-model smoke test remains environment-dependent.
- [x] Model cache/resource instructions documented.

## 11. Status

**In Progress — implementation complete; model-backed verification pending**

## 12. Implementation notes and decisions

The model repository config declares `max_seq_length: 256` and hidden size 384 ([sequence config](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/blob/main/sentence_bert_config.json), [model config](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/blob/main/config.json)). Sentence Transformers documents that inputs beyond `max_seq_length` are truncated ([embedding computation](https://www.sbert.net/docs/sentence_transformer/usage/computing_embeddings.html)). The service reads `model.max_seq_length` and `get_sentence_embedding_dimension()` at runtime instead of relying on config assumptions. It measures each chunk with the loaded tokenizer, special tokens enabled and truncation disabled; any over-limit chunks cause the whole request to fail with count and percentage before inference.

Phase 03's approximate default changed from 500/100 to 200/40 to provide subword/special-token headroom. This is not a guarantee because its word/punctuation approximation differs from the model tokenizer. Existing documents need re-chunking to adopt the new default. Runtime validation remains authoritative. A re-chunk removes prior embeddings for that document.

The current environment has no Sentence Transformers, Transformers, or Torch installed, and has no local document database to inspect. Thus no real chunk truncation percentage or model runtime result is available here. The tests use a deterministic fake model, with a separate opt-in real-model smoke test. See [embedding architecture](../../architecture/embedding-generation.md).

Phase 04.1 adds an immutable model revision, library version metadata, storage protocol and lifecycle recovery checks. The current phase tracker remains In Progress until the verification requirements are run successfully. See [Phase 04.1](../04.1-embedding-verification-and-hardening/README.md).
