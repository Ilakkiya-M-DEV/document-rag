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

  it('generates embeddings and previews only a small part of the vector', async () => {
    const summary = {
      document_id: 'doc-123', chunks_processed: 1, embedding_count: 1,
      embedding_model: 'test/model', model_revision: 'a'.repeat(40), embedding_dimension: 12,
      max_seq_length: 256, sentence_transformers_version: '5.0.0',
      transformers_version: '4.0.0', torch_version: '2.0.0',
      truncated_chunk_count: 0, processing_status: 'completed',
      vector_storage_status: 'ready', collection_name: 'document_chunks_abcd1234',
      stored_embedding_count: 1, collection_record_count: 10, distance_metric: 'cosine',
    }
    const metadata = {
      embedding_id: 'embed-1', chunk_id: 'chunk-1', document_id: 'doc-123',
      chunk_index: 0, page_number: null, page_start: null, page_end: null,
      original_filename: 'notes.txt', embedding_model: 'test/model', model_revision: 'a'.repeat(40),
      embedding_dimension: 12, max_seq_length: 256, sentence_transformers_version: '5.0.0',
      transformers_version: '4.0.0', torch_version: '2.0.0', token_count: 5,
      generated_at: '2026-12-08T10:00:00+00:00',
    }
    vi.mocked(fetch)
      .mockResolvedValueOnce(mockJsonResponse([record]))
      .mockResolvedValueOnce(mockJsonResponse(summary))
      .mockResolvedValueOnce(mockJsonResponse({
        summary, embeddings: [metadata],
        storage: {
          status: 'ready', collection_name: 'document_chunks_abcd1234',
          stored_embedding_count: 1, collection_record_count: 10,
          embedding_model: 'test/model', model_revision: 'a'.repeat(40),
          embedding_dimension: 12, distance_metric: 'cosine',
        },
      }))
      .mockResolvedValueOnce(mockJsonResponse({
        embedding: metadata,
        chunk_text: 'Associated chunk text.',
        vector_dimension: 12,
        vector_preview: [0.123456, -0.5],
      }))
      .mockResolvedValueOnce(mockJsonResponse({
        document_id: 'doc-123', imported_count: 1, skipped_count: 0, failed_count: 0, issues: [],
      }))
      .mockResolvedValueOnce(mockJsonResponse({
        summary,
        embeddings: [metadata],
        storage: {
          status: 'ready', collection_name: 'document_chunks_abcd1234',
          stored_embedding_count: 1, collection_record_count: 10,
          embedding_model: 'test/model', model_revision: 'a'.repeat(40),
          embedding_dimension: 12, distance_metric: 'cosine',
        },
      }))
    render(<DocumentManager />)

    fireEvent.change(await screen.findByLabelText('Inspect document chunks'), {
      target: { value: 'doc-123' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Generate embeddings' }))

    expect(await screen.findByText(/test\/model@aaaaaaaaaaaa/)).toBeInTheDocument()
    expect(screen.getByTestId('vector-storage-summary')).toHaveTextContent('Vector storage: ready')
    fireEvent.click(screen.getByRole('button', { name: 'Preview vector' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Associated chunk text.')
    expect(screen.getByRole('status')).toHaveTextContent('first 2: [0.1235, -0.5000]')
    fireEvent.click(screen.getByRole('button', { name: 'Import legacy JSON embeddings' }))
    expect(await screen.findByTestId('migration-report')).toHaveTextContent('1 imported, 0 skipped, 0 failed')
    expect(screen.getByText(/12 values/)).toBeInTheDocument()
  })
})
