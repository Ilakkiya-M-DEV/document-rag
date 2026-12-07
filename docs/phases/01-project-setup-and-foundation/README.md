# Phase 01: Project Setup and Foundation

## 1. Objective

Establish a minimal React + TypeScript/Vite frontend and Python/FastAPI backend that communicate through a health endpoint.

## 2. Problem being solved

The project needs a runnable, understandable frontend/backend base before document features can be added.

## 3. Technical concepts to understand

Vite development server, React entry point, TypeScript build checking, FastAPI application and route, JSON over HTTP, environment-based frontend configuration, and browser CORS.

## 4. Implementation requirements

Keep client and server responsibilities separate. Configure the API base URL with `VITE_API_BASE_URL`. Expose `GET /api/health` with a stable JSON response. Display loading, connected, and disconnected states. Document local setup and avoid RAG dependencies.

## 5. Expected input and output

Input: no request body. Output: `{"status":"healthy","message":"Document RAG backend is running"}` with HTTP 200 when the backend is available.

## 6. Components involved

`frontend/src/App.tsx`, `frontend/src/components/ConnectionStatus.tsx`, `frontend/src/services/api.ts`, Vite configuration, and `backend/app/main.py`.

## 7. Dependencies

Node.js/npm, React, TypeScript, Vite, Python, FastAPI, and Uvicorn. No database, embedding model, or LLM.

## 8. Testing strategy

Build the frontend; call the health route and check its exact JSON response; load the frontend with the backend available and unavailable to verify both status states. Check browser console for request/runtime errors.

## 9. Acceptance criteria

- Both applications have documented local start commands.
- Health route returns the specified JSON.
- Frontend reads its backend URL from environment configuration and reports connection state.
- Frontend errors are handled visibly; no future-stage functionality is present.

## 10. Completion checklist

- [x] Frontend/backend scaffold and health integration implemented.
- [x] Frontend production build passed.
- [x] Vite app served successfully in the implementation environment.
- [ ] Live backend response and browser console verification (Python was unavailable in the implementation environment).
- [ ] Mark phase completed after the remaining live checks are verified.

## 11. Status

**In Progress** — implementation is present; live backend verification remains.

## 12. Implementation notes and decisions

The frontend uses a small fetch-based service rather than a client library. CORS currently allows the two standard local Vite hostnames. Stage 1 did not add a test framework. Python was unavailable in the initial implementation environment, so the backend was not started there.
