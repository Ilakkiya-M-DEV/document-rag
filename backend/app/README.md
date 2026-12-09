# Backend application package

## Purpose and responsibilities

Contains the FastAPI application and backend modules that implement the HTTP boundary and approved document/RAG processing phases.

## What belongs here

Application construction, route modules, validated schemas, and cohesive domain modules. Active modules include ingestion, chunking, embeddings, vector storage, and Phase 06 semantic retrieval.

## What does not belong here

Frontend code, uploaded user documents, generated model files, secrets, or unrelated scripts.

## Dependencies and interactions

The app depends on FastAPI, Uvicorn, Sentence Transformers, and ChromaDB. The frontend calls its REST API. Processing and storage remain separate from route handlers, with runtime dependencies declared in `backend/requirements.txt`.

## Implementation status

`main.py` creates the API, loads settings, configures CORS and JSON logs, and handles unexpected errors. The API exposes health, document, chunk, embedding, migration, vector-storage inspection, and document-scoped semantic search routes. `vector_store/` persists and searches vectors locally with ChromaDB; Phase 06 returns source passages only and does not generate answers.
