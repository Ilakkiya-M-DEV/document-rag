// @vitest-environment node

import { describe, expect, it } from 'vitest'
import { getHealth } from './healthService'

const mode = import.meta.env.VITE_HEALTH_INTEGRATION_MODE

describe('live FastAPI health integration (opt-in)', () => {
  it.skipIf(mode !== 'connected')('returns the health response over HTTP', async () => {
    await expect(getHealth()).resolves.toEqual({
      status: 'healthy',
      message: 'Document RAG backend is running',
    })
  })

  it.skipIf(mode !== 'stopped')('rejects when the backend is unavailable', async () => {
    await expect(getHealth()).rejects.toBeInstanceOf(TypeError)
  })
})
