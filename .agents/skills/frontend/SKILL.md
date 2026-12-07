# Frontend engineering skill

Apply this guidance to work in `frontend/`. Read the root `AGENTS.md` and `frontend/AGENTS.md` first. Implement only the user-approved roadmap phase.

## React and TypeScript

- Use functional React components and hooks. Give components, props, API data, and state explicit types; avoid `any` and unsafe casts.
- Keep a component focused on one UI responsibility. Extract a reusable component only when it has a clear consumer or behavior worth isolating.
- Keep page composition in `src/`, reusable interface pieces in `src/components/`, and HTTP/data-access code in `src/services/`. Avoid embedding fetch logic throughout views.
- Keep state local unless multiple parts of the UI genuinely need it. Derive display values instead of storing duplicate state. Clean up effects and async work when components unmount.

## API integration and states

- Read the base URL from `VITE_API_BASE_URL`; do not scatter literal environment-specific URLs.
- Centralize endpoint calls and response types in the service layer. Check HTTP status, parse expected response data, and surface useful errors without exposing internals.
- Every async interaction needs an understandable loading, success, empty, and failure state appropriate to the feature. Do not imply a failed request succeeded.

## UI, accessibility, and performance

- Use semantic HTML, keyboard-operable controls, visible focus, associated labels, adequate contrast, and accessible status/error announcements.
- Make layouts usable on narrow screens. Use concise labels, consistent spacing, and clear hierarchy; avoid decorative complexity that obscures the task.
- Use stable list keys, avoid unnecessary effects and state updates, and split code only when it materially improves loading or maintenance.

## Verification and maintenance

- Follow existing Vite/TypeScript configuration and dependency choices. Do not add a state library, UI kit, or test framework without a phase-specific need.
- For frontend behavior changes, run `npm run build`. Add focused component/service tests when a test setup exists or is explicitly requested; document any new test setup.
- Keep `frontend/README.md` and relevant module docs in sync when commands, architecture, or behavior change.
