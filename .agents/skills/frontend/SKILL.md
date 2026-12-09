# Frontend Engineering Skill

## 1. Purpose and Scope

This skill governs all frontend development inside `frontend/`.

The objective is to maintain a clean, scalable, reusable, maintainable, and production-quality React application.

Before making any changes:
1. Read the root `AGENTS.md`.
2. Read `frontend/AGENTS.md`.
3. Read the root project README and relevant frontend/module README files.
4. Understand the existing folder structure and coding conventions.
5. Identify the currently approved roadmap phase.
6. Implement only the work belonging to that phase.

Do not introduce unrelated features, refactor unrelated modules, or move ahead to future phases without approval.

## 2. Technology Stack

- React
- TypeScript
- Vite
- Functional components and React Hooks
- Native Fetch API unless an existing HTTP client is established
- CSS / SCSS based on existing project conventions

Do not introduce additional dependencies without a clear technical requirement and phase approval.

## 3. Mandatory Architecture

Maintain the following separation of responsibilities:

```text
frontend/
├── public/
├── src/
│   ├── assets/
│   ├── components/
│   │   ├── common/
│   │   └── layout/
│   ├── pages/
│   ├── features/
│   │   ├── documents/
│   │   │   ├── components/
│   │   │   ├── hooks/
│   │   │   ├── services/
│   │   │   ├── types/
│   │   │   └── utils/
│   │   └── chat/
│   │       ├── components/
│   │       ├── hooks/
│   │       ├── services/
│   │       ├── types/
│   │       └── utils/
│   ├── services/
│   │   ├── api/
│   │   │   ├── apiClient.ts
│   │   │   ├── apiConfig.ts
│   │   │   ├── apiError.ts
│   │   │   └── apiTypes.ts
│   ├── hooks/
│   ├── utils/
│   ├── constants/
│   ├── types/
│   ├── config/
│   ├── styles/
│   ├── App.tsx
│   └── main.tsx
├── .env.example
├── README.md
└── package.json
```

Create folders only when they have actual consumers or responsibilities. Do not create empty abstractions just to match the structure.

## 4. Component Engineering

- Use functional components and React Hooks.
- Every component must have a clear responsibility.
- Define explicit TypeScript interfaces or types for component props.
- Avoid `any`, unnecessary type assertions, and duplicated component logic.
- Keep page-level composition inside `pages/`.
- Keep feature-specific components inside their corresponding feature folders.
- Place genuinely reusable components inside `components/common/`.
- Extract components when they have independent responsibilities or meaningful reuse.
- Avoid excessively large components.
- Avoid mixing API calls, business logic, and UI rendering inside one component.

## 5. Constants and Configuration Management

Never scatter magic strings, numbers, URLs, or configuration values throughout components.

Use centralized declarations.

Examples:

**constants/apiEndpoints.ts**
- API endpoint paths.
- Endpoint-related shared identifiers.

**constants/appConstants.ts**
- Application-wide fixed values.
- Pagination defaults.
- File size limits.
- Supported file extensions.
- UI-related fixed configuration.

**config/env.ts**
- Environment variables.
- API base URL.
- Runtime configuration.

Example:

```typescript
export const APP_CONFIG = {
  APP_NAME: "Document RAG",
  DEFAULT_PAGE_SIZE: 10,
  MAX_FILE_SIZE_MB: 20,
} as const;
```

```typescript
export const API_ENDPOINTS = {
  HEALTH: "/health",
  DOCUMENTS: "/api/documents",
  CHAT: "/api/chat",
} as const;
```

Rules:
- Do not repeat the same literal across multiple files.
- Do not put unrelated constants into one large file.
- Keep constants close to their logical domain when they are feature-specific.
- Use `as const` for immutable configuration objects where appropriate.
- Validate required environment variables during application initialization.
- Never expose secrets through frontend environment variables.

## 6. Utility and Common Function Management

Before writing a helper function, check whether an equivalent function already exists.

Use the following separation:

**src/utils/**
- Truly application-wide helper functions.
- Date formatting.
- File size formatting.
- String manipulation.
- Common formatting and validation helpers.

**features/<feature>/utils/**
- Feature-specific transformation and processing functions.

**src/hooks/**
- Reusable React-specific behavior.

Rules:
- Keep utility functions pure wherever possible.
- Prefer small functions with one clear responsibility.
- Use explicit input and return types.
- Avoid duplicating helper logic.
- Do not place business-specific processing inside generic utilities.
- Avoid unnecessary utility wrappers around simple expressions.
- Do not create a generic helper until there is a meaningful use case.

## 7. React Hooks and Rendering Rules

### useEffect

Do not use `useEffect` by default.

Use it only when synchronizing React with an external system is necessary, such as:
- Subscribing to an external event.
- Managing WebSocket connections.
- Integrating browser APIs.
- Setting up and cleaning up external subscriptions.
- Synchronizing with an external library.

Avoid using `useEffect` for:
- Calculating values from existing state or props.
- Filtering or transforming arrays for rendering.
- Handling button clicks or form submissions.
- Updating one state variable whenever another state variable changes.
- Triggering logic that can execute directly in an event handler.

Prefer:
- Derived variables.
- `useMemo` when expensive calculations justify it.
- Event handlers.
- Direct state updates.
- Custom hooks when behavior is genuinely reusable.

Every effect must have correct dependencies and cleanup where necessary.

### Array operations

- Use `map()` for rendering lists.
- Use `filter()` for filtering data.
- Use `reduce()` for meaningful aggregation.
- Use `find()` for locating a single item.
- Avoid `forEach()` for JSX generation and unnecessary data transformations.
- Never mutate React state directly.
- Always use stable keys when rendering collections.

### State management

- Keep state local by default.
- Lift state only when multiple components genuinely need it.
- Do not store values that can be derived from existing state.
- Avoid unnecessary global state.
- Do not add Redux or another state library without a phase-specific requirement.

## 8. API Architecture and Handling

All HTTP communication must go through the centralized API layer.

Never write direct `fetch()` or HTTP client calls inside page or presentation components.

### Common API layer

**src/services/api/apiClient.ts**

Responsible for:
- Common HTTP request execution.
- Base URL handling.
- Headers.
- JSON serialization.
- Response parsing.
- HTTP status validation.
- Centralized error handling.
- Request cancellation support when needed.

**src/services/api/apiConfig.ts**

Responsible for:
- API base URL.
- Shared request configuration.
- Environment-based settings.

**src/services/api/apiError.ts**

Responsible for:
- Standard API error types.
- Consistent error extraction.
- User-safe error messages.

**src/services/api/apiTypes.ts**

Responsible for:
- Shared API response contracts.
- Common pagination types.
- Shared request types.

### Feature-specific API services

Every feature must own its API calls.

Example:

```text
features/
├── documents/
│   ├── services/
│   │   ├── documentApi.ts
│   │   └── documentTypes.ts
│   └── ...
├── chat/
│   ├── services/
│   │   ├── chatApi.ts
│   │   └── chatTypes.ts
│   └── ...
```

Rules:
- `apiClient.ts` handles common HTTP mechanics.
- `documentApi.ts` handles document-related endpoints.
- `chatApi.ts` handles chat-related endpoints.
- Each API function must have explicit request and response types.
- Components must consume service functions, not endpoint URLs.
- Do not duplicate base URL, headers, or response parsing logic.
- Keep endpoint-specific payload mapping inside the relevant feature service.
- Never mix unrelated feature APIs into one large service file.

### API state handling

Every asynchronous feature must handle applicable states:
- Loading.
- Success.
- Empty result.
- Failure.
- Retry where appropriate.

Never show a success state when an API request has failed.

Do not expose internal stack traces, database details, or sensitive backend errors to users.

## 9. TypeScript Standards

- Define interfaces or types for API requests and responses.
- Define explicit component prop types.
- Avoid `any`.
- Avoid unsafe `as` assertions.
- Use union types for known states.
- Use optional properties only when the data can genuinely be absent.
- Avoid duplicating type definitions across modules.
- Keep shared types in `src/types/` and feature-specific types within their feature.
- Prefer type narrowing and runtime validation for external data when needed.

## 10. Styling and UI Standards

- Follow the existing design system and styling conventions.
- Avoid inline styles for reusable styling.
- Use consistent spacing, typography, and color tokens.
- Keep responsive behavior in mind.
- Support keyboard navigation.
- Provide visible focus states.
- Use semantic HTML.
- Associate labels with form inputs.
- Provide accessible loading and error announcements.
- Avoid unnecessary animations and decorative UI.

## 11. Performance and Maintainability

- Avoid unnecessary component re-renders.
- Do not use `useMemo` and `useCallback` everywhere.
- Use memoization only when there is a measurable or meaningful benefit.
- Use lazy loading when it materially improves initial loading.
- Avoid unnecessary dependencies.
- Keep components and services focused.
- Avoid premature abstraction.

## 12. Error Handling and Logging

- Handle errors at the appropriate layer.
- Centralize HTTP-level errors.
- Keep feature-specific error handling inside feature logic.
- Display understandable messages.
- Never silently swallow errors.
- Avoid console logging in production code.
- Never log authentication tokens or sensitive document contents.

## 13. Testing and Verification

For every meaningful frontend change:

1. Run TypeScript checks if available.
2. Run existing focused tests.
3. Run `npm run build`.
4. Resolve errors introduced by the change.
5. Do not claim successful verification if a command was not executed.

Do not introduce a new testing framework without approval.

## 14. Documentation

Maintain:
- `frontend/README.md`
- Relevant feature README files.
- Module-level documentation when architecture or behavior changes.

Every major folder README should describe:
- Folder responsibility.
- Important files.
- Dependencies and interactions.
- How to extend the module.
- Relevant commands when applicable.

Do not create documentation that simply repeats the root README.

## 15. Git and Commit Standards

- Work only on the approved roadmap phase.
- Keep changes focused.
- Review `git diff` before committing.
- Never commit generated files, secrets, or environment files.
- Use meaningful conventional commit messages.

Examples:

```text
feat(frontend): implement document upload UI
fix(frontend): handle upload validation errors
refactor(frontend): centralize document API calls
docs(frontend): update feature documentation
test(frontend): add document service tests
```

Do not push without explicit user authorization.

## 16. Final Implementation Report

After completing each approved task, report:

1. What was implemented.
2. Files created or modified.
3. Architecture decisions.
4. Reusable utilities or components introduced.
5. API integration details, if applicable.
6. Tests and build verification.
7. Known limitations.
8. Documentation updated.
9. Git commit details, if committed.

## 17. Non-Negotiable Rules

- Follow existing project architecture.
- No unnecessary `useEffect`.
- No unnecessary `forEach`.
- No magic values scattered across files.
- No duplicate helper functions.
- No direct API calls from UI components.
- No feature API calls in unrelated service modules.
- No `any` unless explicitly justified and approved.
- No unnecessary dependencies.
- No implementation outside the approved roadmap phase.
- No undocumented major architectural changes.

**Primary objective: Write clean, modular, strongly typed, reusable frontend code that can grow without becoming difficult to maintain.**