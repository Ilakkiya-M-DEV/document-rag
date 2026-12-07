# Backend

## Responsibilities

The backend exposes the REST API and will own document extraction, chunking, embedding, vector persistence, retrieval, and local LLM generation as those phases are approved. The current foundation includes only a FastAPI health endpoint.

## Stack and folders

- Python 3.10+ with FastAPI and Uvicorn.
- `app/main.py`: app construction, CORS, lifespan logs, and generic unexpected-error response.
- `app/core/config.py`: environment-driven app title, version, log level, and CORS origins.
- `app/core/logging_config.py`: JSON log formatting.
- `app/api/`: API router and health route.
- `app/schemas/`: validated response models.
- `requirements.txt`: runtime dependencies; `requirements-dev.txt`: test dependencies.

## API architecture

Route handlers should validate HTTP input, call focused application/domain functions, and return typed responses. Keep transport details at the boundary. The current `GET /api/health` route returns a status and message without request data.

Expected response (`200 OK`):

```json
{
  "status": "healthy",
  "message": "Document RAG backend is running"
}
```

## Configuration

Settings are read from `APP_TITLE`, `APP_VERSION`, `LOG_LEVEL`, and comma-separated `CORS_ALLOWED_ORIGINS`. Defaults support local development on port 5173. Keep deployment-specific values out of source code. Never commit `.env` files or document/model data.

## Commands

From `backend/` in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

For backend tests, install `requirements-dev.txt` instead of the runtime-only file and run `pytest` from `backend/`:

```powershell
pip install -r requirements-dev.txt
pytest
```

Open `/docs` on the running server for FastAPI's generated API documentation. Unexpected server errors are logged as structured JSON and return a generic 500 response without internal details.
