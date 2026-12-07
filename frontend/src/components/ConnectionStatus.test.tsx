import { render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ConnectionStatus from './ConnectionStatus'
import { mockJsonResponse } from '../test/mockResponse'

describe('ConnectionStatus', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn())
  })

  it('shows a loading state while the health request is pending', () => {
    vi.mocked(fetch).mockReturnValue(new Promise(() => {}))
    render(<ConnectionStatus />)

    expect(screen.getByText('Checking')).toBeInTheDocument()
    expect(screen.getByText('Checking backend...')).toBeInTheDocument()
  })

  it('shows connected after a healthy response', async () => {
    vi.mocked(fetch).mockResolvedValue(mockJsonResponse({
      status: 'healthy',
      message: 'Document RAG backend is running',
    }))
    render(<ConnectionStatus />)

    expect(await screen.findByText('Connected')).toBeInTheDocument()
    expect(screen.getByText('Document RAG backend is running')).toBeInTheDocument()
  })

  it('shows a readable disconnected state when the network is unavailable', async () => {
    vi.mocked(fetch).mockRejectedValue(new TypeError('Network unavailable'))
    render(<ConnectionStatus />)

    expect(await screen.findByText('Disconnected')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText(
      'Could not reach the backend. Check that FastAPI is running.',
    )).toBeInTheDocument())
  })
})
