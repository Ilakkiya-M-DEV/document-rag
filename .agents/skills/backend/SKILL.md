# Backend Engineering Skill

## 1. Purpose and Scope

This skill governs all backend development inside `backend/`.

The objective is to build a modular, scalable, testable, maintainable Python backend using FastAPI.

The backend must follow clear separation of concerns between:
- API endpoints.
- Business logic.
- Data processing.
- External integrations.
- Database and vector storage.
- Configuration.
- Validation.
- Error handling.

Before implementation:
1. Read root `AGENTS.md`.
2. Read `backend/AGENTS.md`.
3. Read root and backend README files.
4. Inspect the existing architecture.
5. Understand the currently approved roadmap phase.
6. Implement only approved work.

Do not implement future phases without approval.

## 2. Technology Stack

- Python
- FastAPI
- Pydantic
- PyMuPDF
- Sentence Transformers
- ChromaDB
- Ollama
- REST APIs
- Pytest (if included in the approved testing setup)

Follow the existing dependency and environment configuration.

Do not introduce new frameworks or libraries without a clear requirement.

## 3. Mandatory Backend Architecture

Use a modular, responsibility-driven architecture.

```text
backend/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── router.py
│   │   ├── dependencies.py
│   │   └── v1/
│   │       ├── router.py
│   │       ├── health/
│   │       │   ├── router.py
│   │       │   └── schemas.py
│   │       ├── documents/
│   │       │   ├── router.py
│   │       │   └── schemas.py
│   │       └── chat/
│   │           ├── router.py
│   │           └── schemas.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── constants.py
│   │   ├── exceptions.py
│   │   ├── logging.py
│   │   └── security.py
│   │
│   ├── models/
│   │   └── ...
│   │
│   ├── schemas/
│   │   ├── common.py
│   │   └── ...
│   │
│   ├── services/
│   │   ├── document_service.py
│   │   └── chat_service.py
│   │
│   ├── ingestion/
│   │   ├── extractor.py
│   │   ├── validators.py
│   │   └── README.md
│   │
│   ├── chunking/
│   │   ├── chunker.py
│   │   ├── strategies.py
│   │   └── README.md
│   │
│   ├── embeddings/
│   │   ├── embedding_service.py
│   │   └── README.md
│   │
│   ├── vector_store/
│   │   ├── vector_store.py
│   │   └── README.md
│   │
│   ├── retrieval/
│   │   ├── retriever.py
│   │   └── README.md
│   │
│   ├── generation/
│   │   ├── llm_service.py
│   │   └── README.md
│   │
│   ├── utils/
│   │   ├── file_utils.py
│   │   └── text_utils.py
│   │
│   └── integrations/
│       └── ...
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── conftest.py
│
├── scripts/
├── data/
├── .env.example
├── requirements.txt
├── pyproject.toml
└── README.md
```

This is the target architectural reference, not a requirement to create every folder immediately.

Create modules incrementally when their roadmap phase is approved.

## 4. Layer Responsibilities

### API Layer

Location: `app/api/`

Responsible for:
- Defining REST endpoints.
- Request and response validation.
- Calling appropriate service functions.
- Returning appropriate HTTP status codes.
- Handling API-level dependencies.

Rules:
- Keep route handlers thin.
- Do not implement document processing inside endpoints.
- Do not implement embedding generation inside endpoints.
- Do not directly access vector database internals from routes.
- Do not write complex business logic inside route handlers.

### Service Layer

Location: `app/services/`

Responsible for:
- Business workflow orchestration.
- Coordinating multiple processing modules.
- Managing feature-level operations.
- Handling business-level decisions.

Example:

`document_service.py` coordinates:
1. Document validation.
2. Text extraction.
3. Chunking.
4. Embedding generation.
5. Vector storage.

Each step must call its respective module rather than reimplementing its functionality.

### Processing Modules

Each module owns its specific responsibility.

**ingestion/**
- File validation.
- File extraction.
- PDF text extraction.
- Extraction-related metadata.

**chunking/**
- Text splitting.
- Chunk size configuration.
- Overlap handling.
- Chunk metadata.

**embeddings/**
- Embedding model initialization.
- Text-to-vector conversion.
- Batch embedding operations.
- Embedding dimension validation.

**vector_store/**
- Vector database initialization.
- Collection management.
- Document insertion.
- Vector search operations.
- Record deletion and updates.

**retrieval/**
- Similarity search.
- Retrieval configuration.
- Result ranking.
- Retrieval result preparation.

**generation/**
- LLM communication.
- Prompt construction.
- Context preparation.
- Answer generation.
- Model response handling.

Do not combine unrelated processing responsibilities in a single module.

## 5. Constants and Configuration

Never scatter magic values, paths, model names, or configuration values throughout the application.

### Configuration

Use `core/config.py` for environment-driven configuration.

Examples:
- Application environment.
- API host and port.
- Model provider.
- Model names.
- Embedding configuration.
- Vector database configuration.
- Data directory.
- Logging level.

Use Pydantic Settings or the configuration mechanism already established in the project.

### Constants

Use `core/constants.py` for application-wide fixed values.

Feature-specific constants should remain close to their modules when appropriate.

Examples:

```python
DEFAULT_CHUNK_SIZE = 500
DEFAULT_CHUNK_OVERLAP = 50
DEFAULT_TOP_K = 5

SUPPORTED_FILE_EXTENSIONS = {".pdf"}
```

Rules:
- Do not hardcode model names in multiple files.
- Do not repeat file paths throughout the application.
- Do not mix environment configuration with business constants.
- Do not make configurable values unnecessarily fixed.
- Validate configuration at application startup.
- Never commit `.env` files or credentials.

## 6. Utility and Common Function Management

Before creating a helper, search the project for existing functionality.

Use:

**app/utils/**
- Generic file operations.
- Text formatting.
- Common reusable transformations.
- Shared non-business-specific helpers.

**Feature module utilities**
- Ingestion-specific transformations belong in ingestion.
- Chunk-specific helpers belong in chunking.
- Embedding-related helpers belong in embeddings.

Rules:
- Prefer pure functions.
- Use clear function names.
- Add explicit type annotations.
- Use appropriate docstrings for non-obvious logic.
- Avoid duplicate implementations.
- Avoid unnecessary utility abstractions.
- Do not put business workflows into generic helper files.
- Do not create a common utility for a function used only once unless reuse or isolation is justified.

## 7. Python Coding Standards

- Follow PEP 8.
- Use meaningful variable and function names.
- Add type hints for function parameters and return values.
- Prefer explicit data structures.
- Use Pydantic models for request and response validation.
- Use dataclasses where appropriate for internal data structures.
- Avoid `Any` unless justified.
- Avoid unnecessary global mutable state.
- Keep functions focused.
- Avoid excessively long functions.
- Use context managers for resources that require cleanup.
- Avoid circular imports.
- Avoid wildcard imports.
- Do not use mutable default arguments.

Use `pathlib.Path` for filesystem paths.

Prefer specific exception handling instead of broad `except Exception` blocks.

## 8. Function and Processing Design

- Each function should have one clear responsibility.
- Keep functions small enough to understand and test.
- Separate validation, transformation, and persistence.
- Avoid unnecessary nested conditions.
- Avoid duplicate processing.
- Use generators or iterators where they provide a meaningful memory benefit.
- Use batch processing when appropriate.
- Avoid loading large documents entirely into memory when streaming or incremental processing is practical.
- Do not introduce unnecessary asynchronous execution.

### Async rules

Use `async def` when the operation benefits from asynchronous I/O.

Do not automatically make every function asynchronous.

For synchronous operations such as certain PDF processing or model inference, evaluate whether they should run outside the event loop rather than blocking asynchronous API requests.

## 9. API Design and Response Handling

All APIs must follow consistent REST conventions.

### API standards

- Use appropriate HTTP methods.
- Use meaningful resource-based endpoint names.
- Use correct status codes.
- Validate all incoming payloads.
- Define explicit response schemas.
- Return consistent error structures.
- Version APIs when appropriate.

### Response structure

Use a consistent response contract where appropriate.

Example:

```json
{
  "success": true,
  "message": "Document processed successfully",
  "data": {}
}
```

Example error:

```json
{
  "success": false,
  "message": "Document processing failed",
  "error": {
    "code": "DOCUMENT_PROCESSING_ERROR"
  }
}
```

Do not expose stack traces, internal filesystem paths, model credentials, or database internals.

Do not add unnecessary response wrappers to every endpoint if a standard REST response or streaming response is more appropriate.

### API documentation

- Use FastAPI's OpenAPI documentation.
- Add meaningful endpoint descriptions.
- Document request and response models.
- Document expected errors.
- Keep API documentation synchronized with implementation.

## 10. Validation and Error Handling

Implement validation at the correct layer.

**API validation**
- Request payload.
- Required fields.
- File upload constraints.
- Request parameter validation.

**Business validation**
- Document processing eligibility.
- Supported workflow operations.
- Business rules.

**Processing validation**
- File extraction success.
- Empty extracted content.
- Invalid chunks.
- Embedding dimensions.
- Vector database operation results.

Rules:
- Use custom exceptions where meaningful.
- Centralize shared exception definitions.
- Map internal exceptions to appropriate HTTP errors at the API boundary.
- Never silently ignore processing failures.
- Preserve useful diagnostic context in logs.
- Avoid leaking internal details to API consumers.

## 11. External Integrations

Keep integrations isolated from business logic.

Examples:
- Ollama.
- Sentence Transformers.
- ChromaDB.
- Future LLM providers.
- Future embedding providers.

Rules:
- Do not initialize expensive models on every API request.
- Manage model and client lifecycle appropriately.
- Reuse initialized resources safely.
- Avoid hardcoding provider-specific implementation throughout the application.
- Validate integration availability.
- Handle connection timeouts and failures.
- Keep provider-specific code inside the appropriate integration or processing module.
- Do not introduce provider abstractions before there is a real need for them.

## 12. Logging and Monitoring

Use centralized logging configuration.

Log:
- Application startup and shutdown.
- API request failures.
- Document processing status.
- Processing duration.
- Model initialization failures.
- External integration errors.

Do not log:
- API credentials.
- Access tokens.
- Full sensitive document contents.
- Private user information.

Use appropriate log levels:
- DEBUG
- INFO
- WARNING
- ERROR
- CRITICAL

Avoid excessive logging inside loops and processing pipelines.

## 13. Database and Vector Storage

Keep storage operations isolated from business logic.

Rules:
- Do not scatter database operations throughout API endpoints.
- Centralize collection initialization and configuration.
- Use stable document and chunk identifiers.
- Maintain consistent metadata schemas.
- Validate vector dimensions.
- Handle duplicate records and update operations explicitly.
- Handle storage failures.
- Avoid mixing retrieval logic with persistence implementation.
- Make data lifecycle and deletion behavior explicit.

## 14. Testing Standards

Write tests for meaningful functionality.

### Unit tests
- Text extraction.
- Chunk generation.
- Embedding output validation.
- Retrieval logic.
- Utility functions.
- Business rules.

### Integration tests
- API endpoints.
- Document processing workflow.
- Vector storage operations.
- External integration boundaries.

Rules:
- Mock external dependencies where appropriate.
- Do not require actual LLM calls for every unit test.
- Use representative test documents.
- Test failure scenarios, not just successful execution.
- Keep test data separate from production data.

Run relevant tests before marking a phase complete.

## 15. Performance and Resource Management

- Avoid unnecessary model initialization.
- Reuse expensive resources.
- Use batch operations when appropriate.
- Avoid unnecessary document reads.
- Avoid repeated embedding generation.
- Handle large file uploads safely.
- Use appropriate timeouts.
- Avoid blocking FastAPI's event loop with CPU-heavy operations.
- Clean up temporary files.
- Avoid premature parallel processing.

## 16. Documentation

Maintain:
- `backend/README.md`
- Module-specific README files.
- API documentation.
- Architecture documentation.
- Configuration documentation.

Each major module README should explain:

1. Module purpose.
2. Responsibilities.
3. Internal folder structure.
4. Input and output contracts.
5. Dependencies.
6. How other modules interact with it.
7. How to run and test it.
8. How to extend it.

Document architectural decisions when they affect future development.

## 17. Git and Commit Standards

- Implement only approved roadmap work.
- Keep changes focused.
- Review `git diff`.
- Run relevant tests.
- Do not commit secrets or generated data.
- Use conventional commit messages.

Examples:

```text
feat(backend): implement PDF text extraction
feat(backend): add document chunking service
feat(backend): integrate sentence transformer embeddings
fix(backend): handle empty document extraction
refactor(backend): separate retrieval from vector storage
test(backend): add chunking unit tests
docs(backend): document ingestion module
```

Do not push without explicit user authorization.

## 18. Final Implementation Report

After every approved task, report:

1. What was implemented.
2. Files created or modified.
3. Modules affected.
4. Architecture decisions.
5. Utilities and common functions introduced.
6. API changes.
7. Tests executed and results.
8. Known limitations.
9. Documentation updated.
10. Git commit details, if committed.

## 19. Non-Negotiable Rules

- Keep API routes thin.
- Separate business logic from processing logic.
- Never mix unrelated RAG responsibilities.
- Centralize configuration and constants.
- Reuse common utilities.
- Avoid duplicate processing.
- Avoid unnecessary abstractions.
- Avoid unnecessary async operations.
- Do not expose internal errors.
- Do not initialize expensive models per request.
- Do not implement outside the approved roadmap phase.
- Do not leave major architectural changes undocumented.

**Primary objective: Build a modular, reliable, testable backend where every processing responsibility has a clear owner and the RAG pipeline can evolve without tightly coupling its components.**