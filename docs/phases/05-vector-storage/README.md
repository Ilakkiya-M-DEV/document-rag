# Phase 05: Vector Storage

## 1. Objective

Persist chunk text, embeddings, and source metadata in a local ChromaDB collection and retrieve stored records by stable identity.

## 2. Problem being solved

Generated vectors need durable local storage linked to the text and provenance required for retrieval and citations.

## 3. Technical concepts to understand

Collections, persistent client, IDs, metadata constraints, embedding dimensions, upsert/delete, collection configuration, and schema/model version compatibility.

## 4. Implementation requirements

Wrap ChromaDB behind a small storage module. Configure persistence path and collection deliberately. Store chunk IDs, text, vectors, and serializable source metadata. Define duplicate-ingest behavior and deletion semantics. Do not hide storage operations in routes.

## 5. Expected input and output

Input: validated chunk records and matching vectors. Output: persisted collection entries addressable by ID and retrievable with their text and metadata.

## 6. Components involved

Vector store adapter, collection configuration, embedding output, local data directory policy, and storage integration tests.

## 7. Dependencies

ChromaDB plus approved embedding outputs. Keep generated database files out of Git.

## 8. Testing strategy

Use a temporary local collection to test add/upsert, retrieval by ID, metadata/text integrity, duplicate behavior, deletion if in scope, and reopen persistence. Do not require external services.

## 9. Acceptance criteria

Records persist locally with traceable metadata; repeated ingestion behavior is predictable; tests isolate generated data; model/collection mismatch errors are clear.

## 10. Completion checklist

- [ ] Persistence and collection configuration documented.
- [ ] Storage adapter implemented.
- [ ] Persistence and identity tests pass.
- [ ] Local database artifacts ignored by Git.

## 11. Status

**Not Started**

## 12. Implementation notes and decisions

Keep Chroma-specific types behind the adapter so API and processing code depend on project-level operations rather than vendor calls.
