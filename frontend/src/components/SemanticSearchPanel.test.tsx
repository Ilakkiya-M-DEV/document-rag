import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import SemanticSearchPanel from './SemanticSearchPanel'
import { mockJsonResponse } from '../test/mockResponse'
import type { DocumentMetadata } from '../services/documentService'

const documents: DocumentMetadata[] = [{
  document_id: 'doc-123', original_filename: 'security.pdf', file_type: 'pdf',
  file_size: 1_200, uploaded_at: '2026-12-09T12:00:00+00:00',
  processing_status: 'completed', page_count: 2, extraction_status: 'completed',
}]

const response = {
  query: 'How often is training required?', document_id: 'doc-123', document_filename: 'security.pdf',
  embedding_model: 'sentence-transformers/all-MiniLM-L6-v2', model_revision: 'a'.repeat(40),
  collection_name: 'document_chunks_abcd', distance_metric: 'cosine',
  requested_top_k: 2, result_count: 1, stale_references_skipped: 0,
  results: [{
    embedding_id: 'embed-1', chunk_id: 'chunk-1', chunk_index: 0,
    page_number: 2, page_start: 2, page_end: 2, original_filename: 'security.pdf',
    text: 'Annual security awareness training is required.', distance: 0.12,
  }],
}

describe('SemanticSearchPanel', () => {
  it('submits a selected document query and renders ranked source passages', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockJsonResponse(response)))
    render(<SemanticSearchPanel documents={documents} />)

    fireEvent.change(screen.getByLabelText('Document'), { target: { value: 'doc-123' } })
    fireEvent.change(screen.getByLabelText('Question'), {
      target: { value: 'How often is training required?' },
    })
    fireEvent.change(screen.getByLabelText('Results (1–20)'), { target: { value: '2' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search passages' }))

    expect(await screen.findByRole('heading', { name: /retrieved passages/i })).toBeInTheDocument()
    expect(screen.getByText('Rank 1')).toBeInTheDocument()
    expect(screen.getByText('Annual security awareness training is required.')).toBeInTheDocument()
    expect(screen.getByText(/Page 2/)).toBeInTheDocument()
    expect(screen.getByText('cosine distance: 0.120000')).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/documents/doc-123/search'),
      expect.objectContaining({ body: JSON.stringify({ query: 'How often is training required?', top_k: 2 }) }),
    )
  })

  it('shows a loading state while the search request is pending', async () => {
    let resolveRequest: ((value: Response) => void) | undefined
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(new Promise<Response>((resolve) => {
      resolveRequest = resolve
    })))
    render(<SemanticSearchPanel documents={documents} />)
    fireEvent.change(screen.getByLabelText('Document'), { target: { value: 'doc-123' } })
    fireEvent.change(screen.getByLabelText('Question'), { target: { value: 'question' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search passages' }))

    expect(screen.getByRole('status')).toHaveTextContent('Searching document passages')
    resolveRequest?.(mockJsonResponse(response))
    expect(await screen.findByText('Annual security awareness training is required.')).toBeInTheDocument()
  })

  it('shows an empty state and reports backend errors', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(mockJsonResponse({ ...response, result_count: 0, results: [] }))
      .mockResolvedValueOnce(mockJsonResponse({ detail: 'Generate embeddings before searching this document.' }, 409)))
    render(<SemanticSearchPanel documents={documents} />)
    fireEvent.change(screen.getByLabelText('Document'), { target: { value: 'doc-123' } })
    fireEvent.change(screen.getByLabelText('Question'), { target: { value: 'question' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search passages' }))
    expect(await screen.findByText('No passages were returned for this question.')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Search passages' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Generate embeddings before searching this document.')
  })

  it('validates top-K and requires a document selection', () => {
    vi.stubGlobal('fetch', vi.fn())
    render(<SemanticSearchPanel documents={documents} />)
    fireEvent.change(screen.getByLabelText('Question'), { target: { value: 'question' } })
    fireEvent.change(screen.getByLabelText('Results (1–20)'), { target: { value: '21' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search passages' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Select a document')
    fireEvent.change(screen.getByLabelText('Document'), { target: { value: 'doc-123' } })
    fireEvent.click(screen.getByRole('button', { name: 'Search passages' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Top-K must be a whole number')
    expect(fetch).not.toHaveBeenCalled()
  })
})
