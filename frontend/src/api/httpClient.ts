import { API_BASE_URL } from '../constants/config'

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST'
  query?: Record<string, string>
  body?: unknown
  signal?: AbortSignal
}

export async function request<T>(
  path: string,
  { method = 'GET', query, body, signal }: RequestOptions = {},
): Promise<T> {
  const search = query ? `?${new URLSearchParams(query).toString()}` : ''
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}${search}`, {
      method,
      signal,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError('Could not reach the server. Check your connection and try again.', 0)
  }

  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(payload) ?? `Request failed with status ${response.status}.`,
      response.status,
    )
  }
  return payload as T
}

export function extractErrorMessage(payload: unknown): string | null {
  if (typeof payload === 'string') return payload
  if (Array.isArray(payload)) return payload.length ? extractErrorMessage(payload[0]) : null
  if (payload && typeof payload === 'object') {
    const entries = Object.entries(payload as Record<string, unknown>)
    const detail = entries.find(([key]) => key === 'detail' || key === 'non_field_errors')
    const [key, value] = detail ?? entries[0] ?? []
    if (value === undefined) return null
    const message = extractErrorMessage(value)
    if (!message || key === 'detail' || key === 'non_field_errors') return message
    return `${humanizeField(key as string)}: ${message}`
  }
  return null
}

function humanizeField(field: string): string {
  const words = field.replace(/_/g, ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}
