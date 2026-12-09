import { API_BASE_URL } from './apiConfig'

export class ApiError extends Error {
  constructor(message: string, readonly status?: number) {
    super(message)
    this.name = 'ApiError'
  }
}

async function send(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers)
  if (!headers.has('Accept')) headers.set('Accept', 'application/json')
  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })

  if (!response.ok) {
    let message = `Request failed with status ${response.status}.`
    try {
      const payload: unknown = await response.json()
      if (typeof payload === 'object' && payload !== null && 'detail' in payload) {
        const detail = payload.detail
        if (typeof detail === 'string') message = detail
      }
    } catch {
      // Keep the safe status-based message when the server returns no JSON.
    }
    throw new ApiError(message, response.status)
  }

  return response
}

export async function getJson<T>(path: string): Promise<T> {
  const response = await send(path)
  try {
    return await response.json() as T
  } catch {
    throw new ApiError('The backend returned an invalid JSON response.', response.status)
  }
}

export async function postForm<T>(path: string, formData: FormData): Promise<T> {
  const response = await send(path, { method: 'POST', body: formData })
  try {
    return await response.json() as T
  } catch {
    throw new ApiError('The backend returned an invalid JSON response.', response.status)
  }
}

export async function postRequest<T>(path: string): Promise<T> {
  const response = await send(path, { method: 'POST' })
  try {
    return await response.json() as T
  } catch {
    throw new ApiError('The backend returned an invalid JSON response.', response.status)
  }
}

export async function postJson<T, B>(path: string, body: B): Promise<T> {
  const response = await send(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  try {
    return await response.json() as T
  } catch {
    throw new ApiError('The backend returned an invalid JSON response.', response.status)
  }
}

export async function deleteRequest(path: string): Promise<void> {
  await send(path, { method: 'DELETE' })
}
