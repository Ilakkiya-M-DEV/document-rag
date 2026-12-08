# Document RAG Assistant

A local, learning-focused assistant that answers questions using uploaded documents as evidence. The project builds the retrieval-augmented generation (RAG) pipeline from understandable modules so each stage can be inspected and learned independently.

## Problem statement

Finding a reliable answer in a collection of PDFs and text files can require reading each file manually. This project aims to make document-grounded question answering approachable while keeping the evidence and system behavior visible to the user.

## Objectives and planned features

- Accept PDF and TXT documents and extract their text.
- Split text into traceable chunks, retaining source and page metadata.
- Embed chunks and store them in a local vector database.
- Retrieve semantically relevant passages for a question.
- Generate answers from retrieved context, with source references and a clear abstention when the documents do not support an answer.
- Keep the implementation modular and explain the concepts as each phase is completed.

## Technology stack

| Area | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, CSS |
| Backend | Python, FastAPI, Uvicorn |
| PDF extraction | PyMuPDF |
| Embeddings | Sentence Transformers, initially `all-MiniLM-L6-v2` |
| Vector storage | ChromaDB |
| Local generation | Ollama |

Phase 02 adds PyMuPDF and multipart upload support; Phase 03 adds transparent text chunking; Phase 04 adds Sentence Transformer embeddings with local JSON artifacts. Vector storage, retrieval, Ollama, LangChain, and LlamaIndex remain excluded so the pipeline is implemented incrementally.

## High-level architecture

```text
React + TypeScript browser app
          │ JSON over HTTP
          ▼
FastAPI application
  ├── ingestion and extraction
  ├── chunking and metadata
  ├── embedding generation
  ├── vector storage and retrieval
  └── Ollama generation
```

The frontend owns presentation and browser-side API calls. The backend owns document processing, retrieval, and generation. Persistent data and model files stay local during the initial version.

## Project structure

```text
.
├── AGENTS.md
├── .agents/skills/            # Reusable frontend, backend, RAG, and docs guidance
├── backend/
│   ├── AGENTS.md
│   ├── app/                    # FastAPI application and backend modules
│   │   ├── api/                # Health route and API router
│   │   ├── core/               # Environment settings and structured logging
│   │   └── schemas/            # API response models
│   ├── tests/                  # Backend API and configuration tests
│   └── requirements.txt
├── docs/
│   ├── development/            # Coding standards and Git workflow
│   └── phases/                 # Phase briefs and completion tracker
├── frontend/
│   ├── AGENTS.md
│   ├── src/components/         # Reusable interface components
│   ├── src/services/           # HTTP API client
│   └── package.json
└── README.md
```

## Prerequisites

- Node.js and npm
- Python 3.10 or newer

## Setup and run

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite serves the app at `http://localhost:5173`. Copy `frontend/.env.example` to `frontend/.env` to configure `VITE_API_BASE_URL`; the default is `http://localhost:8000`.

### Backend

In a separate terminal:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is at `http://localhost:8000`, with interactive API documentation at `/docs`. `GET /api/health` returns `{"status":"healthy","message":"Document RAG backend is running"}`. Documents use `POST /api/documents/upload`, `GET /api/documents`, `GET /api/documents/{document_id}`, and `DELETE /api/documents/{document_id}`. The default upload limit is 10 MiB; local originals and extracted text metadata persist under `backend/data/`. Configure with `DOCUMENT_STORAGE_DIR`, `DOCUMENT_DATABASE_PATH`, and `MAX_UPLOAD_SIZE_MB`, as well as app/CORS settings. To run backend tests, install `requirements-dev.txt` alongside runtime requirements and run `pytest` from `backend/`.

## Development workflow

Read [AGENTS.md](AGENTS.md) and the relevant directory instructions before changing code. Follow the phase order in [docs/phases/README.md](docs/phases/README.md). For a milestone, inspect Git status, implement only the active phase, run the relevant checks, review the diff, update documentation, and use a Conventional Commit. See [coding standards](docs/development/coding-standards.md) and [Git workflow](docs/development/git-workflow.md).

## Current development status

**Phase 01: Completed. Phases 02–04: In Progress.** Phase 02 adds PDF/TXT upload and extraction, Phase 03 adds chunking, and Phase 04 adds embedding generation. Test completion is limited by Windows App Control blocking PyMuPDF and Node/esbuild; model downloads/inference also require an environment with the ML runtime and Hugging Face access. See the relevant phase briefs. Phase 05 and later remain unstarted. See the [phase tracker](docs/phases/README.md).
