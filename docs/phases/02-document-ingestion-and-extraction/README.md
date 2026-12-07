# Phase 02: Document Ingestion and Extraction

## 1. Objective

Accept PDF and TXT files through the backend and extract readable text while preserving source identity and page information where available.

## 2. Problem being solved

Questions cannot be grounded in files until their contents are safely received and converted into text the later pipeline can process.

## 3. Technical concepts to understand

Multipart upload, content validation, file-size limits, temporary files, PDF page extraction, text encoding, empty/scanned documents, and provenance metadata.

## 4. Implementation requirements

Support only PDF and TXT. Validate size and actual format, use safe temporary-file handling, reject malformed/empty input clearly, and extract PDF text page by page with PyMuPDF. Do not add OCR unless separately approved. Keep processing logic out of route handlers.

## 5. Expected input and output

Input: one supported document upload. Output: a validated document record with a stable identifier, original display name, extracted text sections, page references where applicable, and processing status; errors identify unsupported or unreadable files.

## 6. Components involved

Upload API/schema, ingestion service, TXT and PDF extractors, safe storage policy, frontend upload interaction only if included in the task, and ingestion tests.

## 7. Dependencies

FastAPI upload support and PyMuPDF. Add only dependencies required by the approved scope; no vector database or embedding model in this phase.

## 8. Testing strategy

Use small valid PDF/TXT fixtures plus empty, malformed, oversized, unsupported, and misleading-extension cases. Verify extracted text and page numbering, cleanup behavior, response codes, and that user content is not logged.

## 9. Acceptance criteria

Valid PDF/TXT files produce inspectable text with source metadata; invalid inputs fail safely and predictably; upload limits and formats are documented; no chunking or RAG generation is added.

## 10. Completion checklist

- [ ] Upload contract and limits defined.
- [ ] PDF and TXT extraction implemented.
- [ ] Validation and errors covered by tests.
- [ ] Setup/API documentation updated.

## 11. Status

**In Progress — implementation complete; verification blocked**

## 12. Implementation notes and decisions

Retain page boundaries for PDFs so later chunks and citations can refer back to source pages. Originals use UUID filenames under `backend/data/documents`; SQLite stores display metadata and extracted page text. SQLite provides a durable registry without adding a vector-store dependency. Uploads are staged in 64 KiB reads, capped at 10 MiB by default, and validated by signature/decoding before being committed. Delete removes the original and cascades to extracted text. The browser receives metadata only.

Verification limitation: Windows App Control blocked PyMuPDF's `_mupdf` native extension and Node/esbuild subprocess creation in this environment, so automated suites could not execute here. Run `pytest` from `backend/` and `npm test` plus `npm run build` from `frontend/` where native tools are permitted.
