# Phase 04: Embedding Generation

## 1. Objective

Convert text chunks and user questions into vectors using Sentence Transformers and the initial `all-MiniLM-L6-v2` model.

## 2. Problem being solved

Semantic retrieval requires a numerical representation that places related text and questions near one another in vector space.

## 3. Technical concepts to understand

Dense embeddings, vector dimensions, model loading, inference, normalization, batching, CPU/memory constraints, model caching, and embedding-space compatibility.

## 4. Implementation requirements

Keep model selection/configuration centralized and explicit. Create a focused embedding service for chunks and queries, validate dimensions and empty input, and avoid reloading the model for each request. Do not store vectors in this phase.

## 5. Expected input and output

Input: one or more nonempty strings. Output: corresponding finite numeric vectors of a consistent model-defined dimension, maintaining input order.

## 6. Components involved

Backend embedding module, model configuration, chunk/query call sites, and isolated service tests.

## 7. Dependencies

Sentence Transformers and its required ML runtime; initial model `all-MiniLM-L6-v2`. Document first-run local model download and hardware expectations.

## 8. Testing strategy

Unit-test input validation and batching with a stubbed model. Add a small opt-in local model smoke check for shape, finite values, and stable correspondence; do not make routine tests download the model.

## 9. Acceptance criteria

Configured model produces one valid, consistent vector per input; model lifecycle is managed once; runtime/model errors are clear; no vector persistence or retrieval is added.

## 10. Completion checklist

- [ ] Model config and lifecycle documented.
- [ ] Chunk and query embedding paths implemented.
- [ ] Deterministic stub tests and optional smoke check pass.
- [ ] Model cache/resource instructions documented.

## 11. Status

**Not Started**

## 12. Implementation notes and decisions

Use the same model and preprocessing for document chunks and questions. Changing models later requires re-embedding stored content.
