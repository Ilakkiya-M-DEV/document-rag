# Backend directory instructions

Follow the root [AGENTS.md](../AGENTS.md) and the [backend skill](../.agents/skills/backend/SKILL.md). Keep the API layer thin and put document/RAG domain work in focused modules only when its roadmap phase is requested.

Validate request data at API boundaries, use explicit response schemas for new endpoints, configure origins and other environment-specific values safely, and avoid logging document contents. Read [backend/README.md](README.md) for current commands and API status. Implement only the requested phase and report checks that could not run in the environment.
