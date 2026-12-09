import { describe, expect, it, vi } from 'vitest'
import { ApiError } from './api/apiClient'
import {
  deleteDocument,
  generateDocumentChunks,
  getDocumentChunks,
  generateDocumentEmbeddings,
  getDocumentEmbeddings,
  getEmbeddingPreview,
  listDocuments,
  uploadDocument,
  searchDocument,
  type DocumentMetadata,
} from './documentService'
import { mockJsonResponse } from '../test/mockResponse'

const documentRecord: DocumentMetadata = {
  document_id: 'doc-123',
  original_filename: 'notes.txt',
  file_type: 'txt',
  file_size: 18,
  uploaded_at: '2026-12-07T12:00:00+00:00',
  processing_status: 'completed',
  page_count: null,
  extraction_status: 'completed',
}

describe('documentService', () => {
  it('generates, lists, and previews embedding artifacts through separate endpoints', async () => {
    const summary = {
      document_id: 'doc-123', chunks_processed: 1, embedding_count: 1,
      embedding_model: 'test/model', model_revision: 'a'.repeat(40), embedding_dimension: 12,
      max_seq_length: 256, sentence_transformers_version: '5.0.0',
      transformers_version: '4.0.0', torch_version: '2.0.0',
      truncated_chunk_count: 0, processing_status: 'completed' as const,
      vector_storage_status: 'ready' as const, collection_name: 'document_chunks_abcd1234',
      stored_embedding_count: 1, collection_record_count: 10, distance_metric: 'cosine',
    }
    const metadata = {
      embedding_id: 'embed-1', chunk_id: 'chunk-1', document_id: 'doc-123',
      chunk_index: 0, page_number: 1, page_start: 1, page_end: 1,
      original_filename: 'source.pdf', embedding_model: 'test/model', model_revision: 'a'.repeat(40),
      embedding_dimension: 12, max_seq_length: 256, sentence_transformers_version: '5.0.0',
      transformers_version: '4.0.0', torch_version: '2.0.0', token_count: 5,
      generated_at: '2026-12-08T10:00:00+00:00',
    }
    const inspection = {
      summary,
      embeddings: [metadata],
      storage: {
        status: 'ready' as const, collection_name: 'document_chunks_abcd1234',
        stored_embedding_count: 1, collection_record_count: 10,
        embedding_model: 'test/model', model_revision: 'a'.repeat(40),
        embedding_dimension: 12, distance_metric: 'cosine',
      },
    }
    const preview = {
      embedding: metadata,
      chunk_text: 'Associated chunk text',
      vector_dimension: 12,
      vector_preview: [0.1, 0.2],
    }
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(mockJsonResponse(summary))
      .mockResolvedValueOnce(mockJsonResponse(inspection))
      .mockResolvedValueOnce(mockJsonResponse(preview)))

    await expect(generateDocumentEmbeddings('doc/123')).resolves.toEqual(summary)
    await expect(getDocumentEmbeddings('doc/123')).resolves.toEqual(inspection)
    await expect(getEmbeddingPreview('doc/123', 'embed/1')).resolves.toEqual(preview)
    expect(fetch).toHaveBeenNthCalledWith(
      1,
      expect.stringContaining('/api/documents/doc%2F123/embeddings'),
      expect.objectContaining({ method: 'POST' }),
    )
    expect(fetch).toHaveBeenNthCalledWith(
      3,
      expect.stringContaining('/api/documents/doc%2F123/embeddings/embed%2F1'),
      expect.objectContaining({ method: undefined }),
    )
  })

  it('generates and retrieves chunks for the selected document', async () => {
    const response = {
      document_id: 'doc-123',
      chunking_status: 'completed' as const,
      total_chunks: 1,
      chunks: [{
        chunk_id: 'chunk-1', document_id: 'doc-123', chunk_index: 0,
        page_number: 1, page_start: 1, page_end: 1, text: 'Evidence.',
        token_count: 2, original_filename: 'notes.txt',
      }],
    }
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(mockJsonResponse(response))
      .mockResolvedValueOnce(mockJsonResponse(response)))

    await expect(generateDocumentChunks('doc/123')).resolves.toEqual(response)
    expect(fetch).toHaveBeenNthCalledWith(
      1,
      expect.stringContaining('/api/documents/doc%2F123/chunk'),
      expect.objectContaining({ method: 'POST' }),
    )
    await expect(getDocumentChunks('doc/123')).resolves.toEqual(response)
    expect(fetch).toHaveBeenNthCalledWith(
      2,
      expect.stringContaining('/api/documents/doc%2F123/chunks'),
      expect.objectContaining({ method: undefined }),
    )
  })

  it('uploads a selected file as multipart form data', async () => {
    const file = new File(['meeting notes'], 'notes.txt', { type: 'text/plain' })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockJsonResponse(documentRecord, 201)))

    await expect(uploadDocument(file)).resolves.toEqual(documentRecord)

    const [url, init] = vi.mocked(fetch).mock.calls[0]
    expect(url).toContain('/api/documents/upload')
    expect(init?.method).toBe('POST')
    expect(init?.body).toBeInstanceOf(FormData)
    expect((init?.body as FormData).get('file')).toBe(file)
  })

  it('lists document metadata', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockJsonResponse([documentRecord])))

    await expect(listDocuments()).resolves.toEqual([documentRecord])
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/documents'),
      expect.objectContaining({ method: undefined }),
    )
  })

  it('posts a semantic search query as JSON', async () => {
    const response = {
      query: 'How often?', document_id: 'doc-123', document_filename: 'notes.txt',
      embedding_model: 'test/model', model_revision: 'a'.repeat(40),
      collection_name: 'document_chunks_abcd', distance_metric: 'cosine',
      requested_top_k: 3, result_count: 0, stale_references_skipped: 0, results: [],
    }
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockJsonResponse(response)))

    await expect(searchDocument('doc/123', { query: 'How often?', top_k: 3 })).resolves.toEqual(response)
    const [url, init] = vi.mocked(fetch).mock.calls[0]
    expect(url).toContain('/api/documents/doc%2F123/search')
    expect(init?.method).toBe('POST')
    expect(new Headers(init?.headers).get('Content-Type')).toBe('application/json')
    expect(init?.body).toBe(JSON.stringify({ query: 'How often?', top_k: 3 }))
  })

  it('deletes by URL-encoded document ID and handles an empty 204 response', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockJsonResponse(null, 204)))

    await expect(deleteDocument('doc/123')).resolves.toBeUndefined()
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/documents/doc%2F123'),
      expect.objectContaining({ method: 'DELETE' }),
    )
  })

  it('shows the safe server validation message on upload failure', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      mockJsonResponse({ detail: 'Only PDF and TXT files are supported.' }, 415),
    ))
    const file = new File(['data'], 'image.csv', { type: 'text/csv' })

    await expect(uploadDocument(file)).rejects.toMatchObject({
      name: 'ApiError',
      status: 415,
      message: 'Only PDF and TXT files are supported.',
    } satisfies Partial<ApiError>)
  })
})
