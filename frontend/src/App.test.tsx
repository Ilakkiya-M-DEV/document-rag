import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import App from './App'

describe('App', () => {
  it('renders the foundation layout and connection status', () => {
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(new Promise(() => {})))
    render(<App />)

    expect(screen.getByRole('heading', { name: /a clearer way/i })).toBeInTheDocument()
    expect(screen.getByText('Checking')).toBeInTheDocument()
  })
})
