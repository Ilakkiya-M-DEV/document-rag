# Backend

## Responsibilities

The backend exposes the REST API and will own document extraction, chunking, embedding, vector persistence, retrieval, and local LLM generation as those phases are approved. The current foundation includes only a FastAPI health endpoint.

## Stack and folders

- Python 3.10+ with FastAPI and Uvicorn.
- `app/main.py`: application instance, local development CORS policy, and health route.
- `app/`: application package; future processing modules should be introduced when their roadmap phase begins.
- `requirements.txt`: direct backend dependencies.

## API architecture

Route handlers should validate HTTP input, call focused application/domain functions, and return typed responses. Keep transport details at the boundary. The current `GET /api/health` route returns a status and message without request data.

## Configuration

Frontend dev origins are currently allowed in the local CORS middleware. Keep deployment-specific values out of source code and use validated environment configuration when settings expand. Never commit `.env` files or document/model data.

## Commands

From `backend/` in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `/docs` on the running server for FastAPI's generated API documentation. No backend test framework is configured yet; focused API and processing tests should be added with the relevant implementation phase.
