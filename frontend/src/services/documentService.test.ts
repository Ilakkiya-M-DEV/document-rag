import { describe, expect, it, vi } from 'vitest'
import { ApiError } from './api/apiClient'
import {
  deleteDocument,
  generateDocumentChunks,
  getDocumentChunks,
  listDocuments,
  uploadDocument,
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
