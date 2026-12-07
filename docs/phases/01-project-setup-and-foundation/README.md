# Phase 01: Project Setup and Foundation

## 1. Objective

Establish a maintainable React + TypeScript/Vite frontend and Python/FastAPI backend that communicate through a health endpoint.

## 2. Problem being solved

The project needs a runnable, testable frontend/backend base before document features can be added.

## 3. Technical concepts to understand

Vite development server, React entry point, TypeScript build checking, FastAPI routers and response models, JSON over HTTP, environment configuration, browser CORS, JSON logging, and UI async states.

## 4. Implementation requirements

Keep client and server responsibilities separate. Configure frontend requests with `VITE_API_BASE_URL`; configure backend metadata, logging, and CORS through environment settings. Expose `GET /api/health` with a stable response schema. Display loading, connected, and disconnected states. Return a safe generic error for unexpected failures. Document setup and avoid RAG dependencies.

## 5. Expected input and output

Input: no request body. Output: `{"status":"healthy","message":"Document RAG backend is running"}` with HTTP 200 when the backend is available.

## 6. Components involved

Frontend: `src/App.tsx`, `src/components/ConnectionStatus.tsx`, `src/services/api/`, `src/services/healthService.ts`, and Vite configuration. Backend: `app/main.py`, `app/api/`, `app/core/`, `app/schemas/`, and tests.

## 7. Dependencies

Runtime: Node.js/npm, React, TypeScript, Vite, Python, FastAPI, and Uvicorn. Development tests: Vitest, Testing Library, pytest, and httpx. No database, embedding model, or LLM.

## 8. Testing strategy

Run frontend unit tests and a production build; run backend API/configuration tests; verify live health JSON/status and CORS preflight; exercise the frontend health service with FastAPI running and stopped; render the app headlessly.

## 9. Acceptance criteria

- Both applications have documented local start commands.
- Health route returns the specified JSON and HTTP 200.
- Frontend reads API base URL from environment configuration and reports all connection states.
- API failures are handled visibly without exposing backend internals.
- Backend settings and CORS origins are configurable; application logs are structured.
- No future-stage functionality is present.

## 10. Completion checklist

- [x] Frontend/backend scaffold, reusable API client, health service, and connection states implemented.
- [x] FastAPI router and response schema implemented.
- [x] Environment settings, local CORS, JSON logging, and safe exception handler implemented.
- [x] Frontend: 8 unit tests passed; production build passed.
- [x] Backend: 5 tests passed for health response/status, CORS, configuration, error handling, and JSON logging.
- [x] Live frontend service integration passed with FastAPI running and stopped.
- [x] Live health endpoint returned exact HTTP 200 JSON; CORS preflight allowed the Vite origin.
- [x] Headless Chrome rendered the Connected state; no console errors appeared during the render.
- [x] Root/package docs and `IMPLEMENTATION_LOG.md` updated.

## 11. Status

**Completed**

## 12. Implementation notes and decisions

The frontend uses a shared native-fetch JSON client and a health-specific service; the opt-in live integration tests keep the normal suite independent of a running backend. Backend settings use the standard library, avoiding a settings dependency. JSON logging uses a small standard-library formatter. CORS defaults to `localhost:5173` and `127.0.0.1:5173`, overridable with `CORS_ALLOWED_ORIGINS`. Runtime dependencies remain FastAPI and Uvicorn; test dependencies are kept separate. Machine application control blocked the copied venv interpreter, so verification used the existing `uv`-managed Python 3.11.18 interpreter with packages installed in the project venv's site-packages.
