# Chunking module

## Purpose

Turn extracted page text into deterministic, overlapping passages that can later be embedded or retrieved. This module only segments and stores text; it does not create embeddings or perform retrieval.

## Structure and flow

- `config.py` validates token limit and overlap.
- `tokenizer.py` counts Unicode word runs and individual punctuation marks using a standard-library regular expression.
- `recursive_splitter.py` chooses paragraph boundaries first, then sentence endings, then token boundaries. Long sentences therefore split safely at token boundaries.
- `models.py` defines page inputs and chunk outputs.
- `repository.py` persists chunk content and chunking status in SQLite.
- `service.py` joins pages, creates page ranges and stable IDs, coordinates splitting, and replaces prior results on rerun.

The document service supplies extracted pages. Chunking treats all pages of one document as a single ordered source with a paragraph separator between pages; it never combines separate document IDs. Character offsets map each chunk back to its original page range. `page_number` is the first page for compatibility, and `page_start`/`page_end` represent a multi-page span. TXT sources have null page references. Re-generating chunks invalidates that document's prior embedding artifact so vectors cannot silently refer to stale chunk content.

## Token policy and settings

The count is an explicit approximation, not a model tokenizer: a consecutive Unicode word/number/underscore run is one token and each punctuation/symbol character outside whitespace is one token. Whitespace is a separator. This deterministic policy adds no model dependency, but counts can differ from a future embedding model's tokenizer.

Defaults are 200 approximate tokens per chunk and 40 overlap tokens. These were reduced from 500/100 to leave headroom for Sentence Transformers' subword tokenizer and its special tokens; the actual tokenizer is still checked before inference. Configure backend environment variables `CHUNK_SIZE_TOKENS` and `CHUNK_OVERLAP_TOKENS`. Size must be positive; overlap must be at least zero and smaller than size. The splitter emits no empty chunks and keeps every source token; overlap intentionally repeats tail tokens in the next chunk. It skips a preferred boundary if that would leave no more new tokens than the overlap, preventing tiny repeated chunks at short page/paragraph boundaries. Paragraph and sentence preferences can produce chunks smaller than the configured maximum.

## Output example

For source `Alpha paragraph.\n\nBeta paragraph.` and a large chunk limit, one result contains the entire text, `chunk_index: 0`, `token_count: 6`, document ID, original filename, stable chunk ID, and the page range when available.

## API and persistence

`POST /api/documents/{document_id}/chunk` (200) creates or replaces chunks. `GET /api/documents/{document_id}/chunks` (200) returns `document_id`, `chunking_status`, `total_chunks`, and ordered chunk records. Before generation, status is `not_started`. Missing documents return 404 and documents without extracted text return 400. Reprocessing replaces rows transactionally and deterministic IDs make identical reruns stable. Deleting a document cascades to chunk rows and status.

## Tests and extension

Run `pytest tests/test_chunking.py tests/test_chunking_service.py tests/test_documents_api.py` from `backend/`. Tests cover boundary preference, overlap/reconstruction, limits, Unicode, invalid configuration, empty documents, persistence, repeat generation, and page ranges. If later model alignment requires a real tokenizer, add it deliberately and update the token policy and tests; do not silently change this approximation.
