# Planned deployment architecture

This document describes a future deployment target. Phase 05 now uses local persistent ChromaDB for development; it does not deploy services, migrate SQLite, replace local originals, or configure managed ChromaDB.

```mermaid
flowchart LR
    Browser[React + TypeScript] -->|HTTPS JSON API| API[FastAPI service]
    Browser -->|static assets| Vercel[Vercel frontend]
    API --> Postgres[(Managed PostgreSQL\ndocuments, pages, chunks, status)]
    API --> Objects[(Durable object storage\noriginal PDF/TXT files)]
    API --> Chroma[(Managed or persistent ChromaDB\nchunk vectors and metadata)]
    API --> Inference[Inference provider interface]
    Inference --> Local[Local Sentence Transformers / Ollama]
    Inference --> Hosted[Hosted embedding / generation provider]
```

## Planned responsibilities

- **React frontend:** static application hosted on Vercel. `VITE_API_BASE_URL` points to the separately hosted API. Browser configuration contains no provider credentials.
- **FastAPI backend:** separately hosted service owns document validation, extraction, chunking, model-provider adapters, and database/vector/object-storage coordination. CORS origins, secrets, provider URLs, and storage connection values are backend environment settings.
- **PostgreSQL:** managed relational store for document metadata, extracted pages, chunk records, and processing state. The current SQLite schema is not migrated in Phase 04.1.
- **ChromaDB:** local persistent storage is implemented for development in Phase 05. The future deployment must choose managed or separately hosted persistent storage and preserve the same collection compatibility rules for model revision, library provenance, dimension, and distance metric.
- **Object storage:** durable storage for original uploaded files, using generated object keys and an explicit retention/deletion policy. Current originals remain on local disk.
- **Inference provider abstraction:** a backend interface will allow local and hosted embedding/generation providers while keeping provider-specific credentials server-side. Current code still directly wraps Sentence Transformers for chunk embeddings; no hosted provider has been integrated.

## Deployment decisions still open

Choose a backend host, PostgreSQL provider, ChromaDB hosting/persistence mode, object-store provider, secret-management mechanism, backup/retention policy, and whether embedding inference remains local or uses a hosted provider. Evaluate network transfer and document privacy before selecting hosted inference. Those choices belong to the relevant deployment and integration work, not this phase.
