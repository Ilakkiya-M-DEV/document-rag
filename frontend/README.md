# Frontend

## Responsibilities

The frontend presents the local Document RAG Assistant and communicates with FastAPI. It checks backend health, provides PDF/TXT upload/list/delete, lets users generate and inspect chunks and embeddings, and provides document-scoped semantic retrieval for ranked source passages. It does not generate answers or provide chat.

## Stack and folders

- React and React DOM for UI; TypeScript for typed application code; Vite for local development and builds; CSS for styling.
- `src/App.tsx`: current top-level layout.
- `src/components/`: reusable interface components, including backend connection status.
- `src/services/api/`: shared HTTP client and API base URL configuration.
- `src/services/healthService.ts`: typed health-check endpoint.
- `src/services/documentService.ts`: typed document, chunk, embedding, vector storage, and JSON migration API operations.
- `src/components/DocumentManager.tsx`: document lifecycle, chunk inspection, and embedding preview UI.
- `src/components/SemanticSearchPanel.tsx`: document selection, query, top-K, and ranked source passages.
- `src/main.tsx`, `src/style.css`: app entry and global styles.

## Component organization

Keep components focused and accessible. Components own presentation and local interaction state; API transport belongs in `src/services/`. Avoid introducing page/state-management layers until feature complexity needs them.

## API integration and configuration

`src/services/api/apiClient.ts` centralizes JSON HTTP handling; `apiConfig.ts` reads `VITE_API_BASE_URL`; `healthService.ts` validates the health payload. The document service posts semantic queries to `POST /api/documents/{id}/search`. Copy `.env.example` to `.env` to override the local default. Vite exposes only variables prefixed with `VITE_` to browser code; never put secrets there. The connection component shows checking, connected, and disconnected states.

## Commands

```powershell
npm install
npm run dev
npm run build
npm test
npm run preview
```

Run these from `frontend/`. The production build runs TypeScript project checks and Vite bundling. `npm test` covers API services, health states, document lifecycle, chunk inspection, embedding generation/preview, vector storage status, migration reporting, and retrieval query submission/loading/results/empty/error/top-K states. Embedding summaries display model provenance, Chroma collection/count/metric, and migration totals. Retrieval results show rank, source passage, filename, page/chunk position, and the metric-labelled raw distance.
