# Frontend

## Responsibilities

The frontend presents the local Document RAG Assistant and communicates with FastAPI through JSON HTTP requests. In the current foundation stage it renders a small landing layout and checks whether the backend health endpoint is reachable. Document upload and chat are future phases.

## Stack and folders

- React and React DOM for UI; TypeScript for typed application code; Vite for local development and builds; CSS for styling.
- `src/App.tsx`: current top-level layout.
- `src/components/`: reusable interface components, including backend connection status.
- `src/services/`: API requests and response types.
- `src/main.tsx`, `src/style.css`: app entry and global styles.

## Component organization

Keep components focused and accessible. Components own presentation and local interaction state; API transport belongs in `src/services/`. Avoid introducing page/state-management layers until feature complexity needs them.

## API integration and configuration

`src/services/api.ts` reads `VITE_API_BASE_URL` and calls `GET /api/health`. Copy `.env.example` to `.env` to override the local default. Vite exposes only variables prefixed with `VITE_` to browser code; never put secrets there. The connection component shows checking, connected, and disconnected states.

## Commands

```powershell
npm install
npm run dev
npm run build
npm run preview
```

Run these from `frontend/`. The production build runs TypeScript project checks and Vite bundling. No separate frontend test runner is configured yet; add one when a phase requires it and document the setup.
