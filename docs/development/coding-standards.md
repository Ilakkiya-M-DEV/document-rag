# Coding standards

These standards apply across the repository. Read the root `AGENTS.md` and the relevant frontend/backend skill for task-specific guidance.

## Naming and file organization

- Use descriptive names. TypeScript components and types use PascalCase; functions and variables use camelCase. Python modules/functions/variables use `snake_case`, classes use `PascalCase`, and constants use `UPPER_SNAKE_CASE`.
- Keep modules cohesive and focused. Put reusable React UI in `frontend/src/components/`, API calls in `frontend/src/services/`, API boundaries in FastAPI routes, and processing in backend domain modules.
- Avoid empty directories and speculative abstractions. Add a module only when the approved phase needs it.

## Formatting and type safety

- Follow the existing TypeScript strict compiler settings. Type public props, API payloads, and return values; avoid `any` and unsafe assertions.
- Use Python type annotations for public functions and explicit Pydantic schemas at API boundaries. Keep formatting consistent with surrounding code; introduce formatter/linter tooling only when agreed and documented.

## Errors and logging

- Validate untrusted input at boundaries and return useful, stable errors with appropriate status codes.
- Do not silently swallow exceptions. Log operational context, but never credentials or full document contents. Keep stack traces and local paths out of user responses.

## Environment variables and configuration

- Keep hostnames, model names, and environment-specific paths configurable. Document each variable, safe defaults, and required status.
- Prefix Vite variables with `VITE_` only when they are safe to expose publicly. Never put secrets in browser variables.
- Ignore `.env`, local databases, uploaded documents, model caches, virtual environments, and build output in Git.

## Dependency management

- Add the smallest direct dependency set needed for the active phase. Update package lockfiles/requirements and setup docs together.
- Do not add LangChain or LlamaIndex to the initial pipeline. Do not add future-phase dependencies prematurely.
- Keep generated artifacts and vendored dependencies out of commits.

## Testing

- Write unit tests for deterministic processing and component/service behavior. Use integration tests for API contracts, persistence, and pipeline boundaries.
- Isolate files, databases, and model calls. Normal tests should not download models or require a running external service.
- Run relevant checks before commit and document unavailable checks truthfully. Do not report unexecuted tests as passing.
