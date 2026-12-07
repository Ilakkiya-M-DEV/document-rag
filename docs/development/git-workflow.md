# Git workflow

## Branches

Use short descriptive branches with a type prefix: `feat/document-upload`, `fix/health-timeout`, `docs/project-standards`, or `chore/dependency-update`. Keep each branch focused on one logical milestone.

## Commits

Use Conventional Commits: `<type>(optional-scope): imperative summary`. Common types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, and `build`.

Examples:

- `feat(frontend): add document upload interface`
- `feat(backend): implement document ingestion API`
- `feat(rag): implement semantic retrieval`
- `fix(backend): handle invalid PDF uploads`
- `docs: update retrieval phase documentation`
- `chore: configure project development environment`

Make one focused commit per verified logical milestone. Do not include unrelated edits, secrets, `.env`, uploaded files, model files, local databases, virtual environments, dependencies, or generated build output.

## Before committing

1. Inspect `git status`, branch, and remotes; preserve pre-existing user changes.
2. Complete only the explicitly requested scope.
3. Run relevant checks and record their results.
4. Review `git diff` and staged changes for correctness, secrets, and generated files.
5. Update relevant README, API, and phase documentation.
6. Stage explicit paths and create a meaningful Conventional Commit.

## Pull requests and documentation

PRs should state purpose, scope, key decisions, tests run, known limitations, and screenshots for UI changes where useful. Link related issues when available. Keep API examples and phase status aligned with implementation. Never mark future work complete.

## Push workflow and safety

- Inspect the configured remote and upstream before pushing. Push only the current task branch to its matching remote branch; report the exact branch/remote result.
- If no remote, authentication, or permissions prevent a push, report the concrete issue and leave the local commit intact.
- Never force-push, rewrite existing shared history, use destructive reset/clean commands, or overwrite unrelated work.
- Do not invent a remote URL. Do not push secrets or user data. Confirm a successful push with Git's result and, where available, a follow-up remote/upstream check.
