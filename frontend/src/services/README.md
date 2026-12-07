# Frontend services

## Purpose and responsibilities

Centralizes browser-to-backend communication and the TypeScript types for API data.

## What belongs here

Small endpoint functions that handle HTTP requests, status checks, and response parsing. Keep the configured API base URL in one place.

## What does not belong here

React markup, component state, backend business rules, credentials, or environment-specific URLs scattered across the UI.

## Dependencies and interactions

Services use browser APIs such as `fetch` and are called by components or application hooks. They communicate with FastAPI JSON endpoints.

## Implementation status

`api/apiClient.ts` centralizes JSON HTTP handling, `api/apiConfig.ts` reads the API base URL, `healthService.ts` validates the health payload, and `documentService.ts` handles upload/list/delete requests. Add endpoint-specific services alongside explicitly requested API features.
