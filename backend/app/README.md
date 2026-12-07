# Backend application package

## Purpose and responsibilities

Contains the FastAPI application and backend modules that implement the HTTP boundary and, in later approved phases, document/RAG processing.

## What belongs here

Application construction, route modules, validated schemas, and cohesive domain modules. Add subpackages for ingestion, chunking, embeddings, retrieval, generation, or vector storage only when the corresponding phase is active.

## What does not belong here

Frontend code, uploaded user documents, generated model files, secrets, or unrelated scripts.

## Dependencies and interactions

The current app depends on FastAPI and Uvicorn. The frontend calls its REST API. Future modules should keep processing separate from route handlers and declare dependencies in `backend/requirements.txt`.

## Implementation status

`main.py` creates the API, loads settings, configures CORS and JSON logs, and handles unexpected errors. `api/routes/health.py` implements `GET /api/health` using the response schema in `schemas/health.py`. RAG modules are not implemented.
