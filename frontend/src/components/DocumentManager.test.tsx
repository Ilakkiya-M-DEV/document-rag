import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import DocumentManager from './DocumentManager'
import { mockJsonResponse } from '../test/mockResponse'

const record = {
  document_id: 'doc-123',
  original_filename: 'notes.txt',
  file_type: 'txt' as const,
  file_size: 18,
  uploaded_at: '2026-12-07T12:00:00+00:00',
  processing_status: 'completed' as const,
  page_count: null,
  extraction_status: 'completed' as const,
}

describe('DocumentManager', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn())
  })

  it('shows an empty state after loading the document list', async () => {
    vi.mocked(fetch).mockResolvedValue(mockJsonResponse([]))
    render(<DocumentManager />)

    expect(await screen.findByText(/your library is empty/i)).toBeInTheDocument()
    expect(screen.getByLabelText('Add a PDF or TXT file')).toHaveAttribute(
      'accept',
      '.pdf,.txt,application/pdf,text/plain',
    )
  })

  it('uploads a selected TXT and shows the returned metadata', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(mockJsonResponse([]))
      .mockResolvedValueOnce(mockJsonResponse(record, 201))
    render(<DocumentManager />)

    const file = new File(['meeting notes'], 'notes.txt', { type: 'text/plain' })
    fireEvent.change(screen.getByLabelText('Add a PDF or TXT file'), {
      target: { files: [file] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Upload document' }))

    expect(await screen.findByText('Uploaded notes.txt.')).toBeInTheDocument()
    expect(screen.getByText('notes.txt')).toBeInTheDocument()
  })

  it('keeps the document list visible and reports upload errors', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(mockJsonResponse([]))
      .mockResolvedValueOnce(mockJsonResponse({ detail: 'The file is too large.' }, 413))
    render(<DocumentManager />)

    fireEvent.change(screen.getByLabelText('Add a PDF or TXT file'), {
      target: { files: [new File(['x'], 'large.txt', { type: 'text/plain' })] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Upload document' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('The file is too large.')
    expect(screen.getByText(/your library is empty/i)).toBeInTheDocument()
  })

  it('removes a document after the delete request succeeds', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(mockJsonResponse([record]))
      .mockResolvedValueOnce(mockJsonResponse(null, 204))
    render(<DocumentManager />)

    fireEvent.click(await screen.findByRole('button', { name: 'Delete notes.txt' }))

    expect(await screen.findByText('Deleted notes.txt.')).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByText('notes.txt')).not.toBeInTheDocument())
  })

  it('generates and displays chunk text, index, page, and total', async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(mockJsonResponse([record]))
      .mockResolvedValueOnce(mockJsonResponse({
        document_id: 'doc-123',
        chunking_status: 'completed',
        total_chunks: 1,
        chunks: [{
          chunk_id: 'chunk-1', document_id: 'doc-123', chunk_index: 0,
          page_number: 1, page_start: 1, page_end: 2,
          text: 'Text from both pages.', token_count: 5,
          original_filename: 'notes.txt',
        }],
      }))
    render(<DocumentManager />)

    fireEvent.change(await screen.findByLabelText('Inspect document chunks'), {
      target: { value: 'doc-123' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Generate chunks' }))

    expect(await screen.findByRole('heading', { name: /generated chunks/i })).toBeInTheDocument()
    expect(screen.getByText('1')).toBeInTheDocument()
    expect(screen.getByText('Chunk 1')).toBeInTheDocument()
    expect(screen.getByText('Pages 1–2 · 5 tokens')).toBeInTheDocument()
    expect(screen.getByText('Text from both pages.')).toBeInTheDocument()
  })
})
