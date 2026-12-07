import { ApiError, getJson } from './api/apiClient'

export interface HealthResponse {
  status: 'healthy'
  message: string
}

function isHealthResponse(value: unknown): value is HealthResponse {
  if (typeof value !== 'object' || value === null) return false

  const response = value as Record<string, unknown>
  return response.status === 'healthy' && typeof response.message === 'string'
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await getJson<unknown>('/api/health')
  if (!isHealthResponse(response)) {
    throw new ApiError('The backend returned an unexpected health response.')
  }
  return response
}
