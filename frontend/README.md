# Frontend

## Responsibilities

The frontend presents the local Document RAG Assistant and communicates with FastAPI. It checks backend health, provides PDF/TXT upload/list/delete, and lets users generate and inspect chunks and embeddings. Chat and retrieval remain future phases.

## Stack and folders

- React and React DOM for UI; TypeScript for typed application code; Vite for local development and builds; CSS for styling.
- `src/App.tsx`: current top-level layout.
- `src/components/`: reusable interface components, including backend connection status.
- `src/services/api/`: shared HTTP client and API base URL configuration.
- `src/services/healthService.ts`: typed health-check endpoint.
- `src/services/documentService.ts`: typed document and chunk API operations.
- `src/components/DocumentManager.tsx`: document lifecycle, chunk inspection, and embedding preview UI.
- `src/main.tsx`, `src/style.css`: app entry and global styles.

## Component organization

Keep components focused and accessible. Components own presentation and local interaction state; API transport belongs in `src/services/`. Avoid introducing page/state-management layers until feature complexity needs them.

## API integration and configuration

`src/services/api/apiClient.ts` centralizes JSON HTTP handling; `apiConfig.ts` reads `VITE_API_BASE_URL`; `healthService.ts` validates the health payload. Copy `.env.example` to `.env` to override the local default. Vite exposes only variables prefixed with `VITE_` to browser code; never put secrets there. The connection component shows checking, connected, and disconnected states.

## Commands

```powershell
npm install
npm run dev
npm run build
npm test
npm run preview
```

Run these from `frontend/`. The production build runs TypeScript project checks and Vite bundling. `npm test` covers API services, health states, document lifecycle, chunk inspection, and embedding generation/preview. Embeddings use `POST /api/documents/{id}/embeddings`; metadata and short vector previews are loaded through the embedding inspection endpoints.
