# Phase 04.1: Embedding Verification and Hardening

## Objective

Make Phase 04 embedding outputs reproducible, prevent stale JSON artifacts from being reported as current, and prepare a storage seam for Phase 05. This phase does not add ChromaDB, retrieval, chat, or deployment.

## Problem and concepts

An embedding is meaningful only in its model's vector space. A model name alone can point at a changing Hub revision, while the existing document chunks and embedding JSON files are stored separately. This phase pins the default model revision, records runtime package versions, makes the artifact store replaceable behind a protocol, and handles legacy, stale, missing, and failed writes deliberately.

Concepts: immutable model revisions, vector-space compatibility, package provenance, compensating cleanup, atomic file replacement, backward-compatible artifact formats, and adapter interfaces.

## Requirements and implementation

- Load the default `sentence-transformers/all-MiniLM-L6-v2` from an immutable 40-character commit SHA. `EMBEDDING_MODEL_NAME` and `EMBEDDING_MODEL_REVISION` remain environment-configurable; revision overrides must be commit SHAs.
- Include model revision and installed Sentence Transformers / Transformers / PyTorch versions in embedding records, API summaries, and embedding IDs.
- Keep actual tokenizer-limit checks before inference and reject the full request if any chunk exceeds the loaded model's effective limit.
- Keep atomic per-document JSON artifacts and support reading Phase 04 format version 1 with model provenance reported as unknown.
- Inject the `EmbeddingArtifactStore` protocol into generation and document routes. Keep `LocalEmbeddingArtifactStore` as the current implementation.
- Prevent metadata/detail inspection from returning artifact records whose chunk IDs no longer match the current saved chunks. Regeneration can replace an invalid artifact.
- If document deletion fails after artifact removal, attempt to restore the previous valid artifact. If restoration also fails, return a safe storage error.
- Provide an opt-in CPU verification test and a standalone JSON-report command for real model revision, versions, tokenizer, modules, limit, dimension, vector norm, repeat output, and over-limit rejection.

## Data flow

```text
Saved SQLite chunks
  -> EmbeddingGenerationService
  -> EmbeddingService + pinned SentenceTransformer revision
  -> model-tokenizer limit check
  -> finite vectors with model/library provenance
  -> EmbeddingArtifactStore protocol
  -> LocalEmbeddingArtifactStore (atomic JSON, format v2)
```

The document and chunk databases remain SQLite. Original files remain in local filesystem storage. Planned deployment architecture is described separately in [deployment architecture](../../architecture/deployment.md); no deployment services are implemented by this phase.

## Components and configuration

- `backend/app/embeddings/model_loader.py`: cache keyed by model name, revision, and device.
- `backend/app/embeddings/service.py`: model info, package versions, actual tokenizer checks, inference, vector validation, and revision-aware IDs.
- `backend/app/embeddings/storage.py`: `EmbeddingArtifactStore` protocol and JSON implementation.
- `backend/app/embeddings/generation_service.py`: generation and active-chunk/artifact consistency checks.
- `backend/scripts/verify_embedding_model.py`: explicit CPU verification report.

Settings: `EMBEDDING_MODEL_NAME`, `EMBEDDING_MODEL_REVISION`, `EMBEDDING_DEVICE`, `EMBEDDING_BATCH_SIZE`, and `EMBEDDING_STORAGE_DIR`. Runtime model files use Hugging Face's default cache unless `HF_HOME` or `HF_HUB_CACHE` is set.

## Verification commands

From `backend/`, after installing `requirements.txt` and allowing the model download:

```powershell
$env:EMBEDDING_DEVICE = "cpu"
$env:RUN_REAL_EMBEDDING_TEST = "1"
pytest -q tests/test_real_embedding_smoke.py
python -m scripts.verify_embedding_model
```

Run the regular unit and API tests separately:

```powershell
pytest -q tests/test_embeddings.py
pytest -q tests/test_embeddings_api.py
```

From `frontend/`:

```powershell
npm test
npx tsc -b --pretty false
npm run build
```

## Acceptance checklist and status

- [x] Default model revision pinned and revision override validated.
- [x] Revision and runtime library versions included in identity and persisted metadata.
- [x] Storage protocol introduced without replacing the JSON store.
- [x] Legacy artifact reads, stale chunk detection, atomic replacement, and delete compensation implemented.
- [x] Real model smoke test and repeatable verification command added.
- [ ] Backend unit/API tests, frontend tests/build, and real CPU model inference executed successfully.

**Status: In Progress — implementation is present; runtime/test verification is blocked on this host.** The local virtual environment does not contain Sentence Transformers, Transformers, or Torch. Windows App Control has blocked the Python executable and esbuild process in prior verification. No actual model values, runtime L2 norms, or test pass counts are claimed. Use the commands above on a permitted development machine. Phase 05 has since begun; see its phase brief.

## Decisions and limitations

The default model revision is pinned to `5641a7880f40ebf4035d05e60c5f9b7a9c272c84`, an immutable model repository commit. Old format-v1 records remain readable but have null revision and library-version fields, so they are visibly untracked and should be regenerated before indexing. The JSON store's atomic write protects a single artifact file; SQLite plus filesystem state still cannot share a transaction. Compensating recovery and stale-record checks cover common failures without distributed transaction machinery.

The real-model smoke test is opt-in to avoid downloads during routine tests. Until it runs, tokenizer class, actual sequence limit, dimension, normalization behavior, and CPU repeatability remain unverified locally.
