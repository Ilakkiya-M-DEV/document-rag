# Retrieval module

The retrieval package coordinates document-scoped semantic search. `RetrievalService` validates the query and document state, checks Chroma provenance against the configured cached embedding model, embeds the query, calls the `VectorStore` search interface, and resolves ranked chunk IDs against SQLite chunks.

The module returns source passages and raw metric distances. It does not generate answers or interpret distance as a percentage. Missing SQLite chunks are skipped and counted. See [semantic retrieval architecture](../../../docs/architecture/semantic-retrieval.md) and [Phase 06](../../../docs/phases/06-semantic-retrieval/README.md).

Run the focused suite from `backend/` with `pytest -q tests/test_retrieval.py`. The retrieval fixture experiment is independent of production code and can be run with `python -m scripts.evaluate_retrieval_fixture`.
