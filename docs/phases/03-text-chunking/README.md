# Phase 03: Text Chunking

## 1. Objective

Split extracted document text into bounded, overlapping passages suitable for embedding and later retrieval.

## 2. Problem being solved

Whole documents are too large and too imprecise to embed and retrieve as a single unit; passage boundaries must retain useful context.

## 3. Technical concepts to understand

Chunk size, overlap, token versus character counts, paragraph/sentence boundaries, source metadata propagation, deterministic IDs, and boundary conditions.

## 4. Implementation requirements

Implement a transparent deterministic chunking function. Preserve document ID, source name, page range or page number, and stable chunk order/ID. Avoid dropping text and test how whitespace and short documents behave. Keep chunk settings configurable and documented.

## 5. Expected input and output

Input: extracted text sections carrying source/page metadata. Output: ordered chunks with text, stable identity, source/page metadata, and chunk position.

## 6. Components involved

Backend chunking module, ingestion output model, chunk metadata schema, and unit tests; no UI changes unless explicitly requested.

## 7. Dependencies

Python standard library initially. A tokenizer dependency requires a demonstrated model-alignment need and explicit documentation.

## 8. Testing strategy

Test empty and short content, exact-size boundaries, multi-boundary text, overlap, whitespace, Unicode, metadata retention, deterministic output, and reconstruction coverage.

## 9. Acceptance criteria

Chunks respect the documented size/overlap policy, source metadata remains traceable, repeated input yields stable output, and chunking introduces no retrieval/model functionality.

## 10. Completion checklist

- [x] Chunk policy selected and explained.
- [x] Reusable chunker implemented.
- [ ] Metadata and boundary tests pass.
- [x] Documentation includes a small input/output example.

## 11. Status

**In Progress — implementation complete; verification pending**

## 12. Implementation notes and decisions

The splitter uses a deterministic standard-library approximation: Unicode word/number/underscore runs and individual punctuation marks count as tokens; whitespace separates tokens. Defaults are now 200 approximate tokens and 40 overlap tokens, configurable with `CHUNK_SIZE_TOKENS` and `CHUNK_OVERLAP_TOKENS`. They were reduced from 500/100 to leave headroom for the Phase 04 model's subword pieces and special tokens. This is a safety margin, not a token-count guarantee: embedding generation measures actual model-tokenizer lengths and refuses over-limit input. The smaller chunks increase chunk count and reduce repeated context; existing documents must be re-chunked to use the new defaults. Size must be positive; overlap is non-negative and less than size.

The splitter prefers paragraph boundaries, then sentence-ending punctuation, then token boundaries. It joins a document's extracted pages with a paragraph separator and retains `page_number` (first page), `page_start`, and `page_end`; TXT page references are null. Overlap repeats preceding tokens between adjacent chunks. Chunk IDs are stable for identical document ID/index/content. Reprocessing replaces stored rows and sets chunking status; document deletion cascades to chunks. No headings are inferred because extraction does not currently provide reliable section structure.

Example: `Alpha paragraph.\n\nBeta paragraph.` under a sufficiently large limit produces one chunk with all source text, `chunk_index: 0`, and an approximate token count of 6.

Verification pending: Windows App Control blocked PyMuPDF's native extension and Node/esbuild startup in the prior attempt. Run `pytest` from `backend/`, plus `npm test` and `npm run build` from `frontend/` where these tools are permitted.
