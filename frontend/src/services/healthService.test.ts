import { describe, expect, it, vi } from 'vitest'
import { ApiError } from './api/apiClient'
import { getHealth } from './healthService'
import { mockJsonResponse } from '../test/mockResponse'

describe('getHealth', () => {
  it('returns the health payload from the backend', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockJsonResponse({
      status: 'healthy',
      message: 'Document RAG backend is running',
    })))

    await expect(getHealth()).resolves.toEqual({
      status: 'healthy',
      message: 'Document RAG backend is running',
    })
  })

  it('reports an unsuccessful HTTP response', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockJsonResponse(null, 503)))

    await expect(getHealth()).rejects.toMatchObject({
      name: 'ApiError',
      status: 503,
    })
  })

  it('rejects a response with the wrong shape', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockJsonResponse({ status: 'unknown' })))

    await expect(getHealth()).rejects.toBeInstanceOf(ApiError)
  })

  it('preserves network failures for the UI to handle', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Network unavailable')))

    await expect(getHealth()).rejects.toThrow('Network unavailable')
  })
})
