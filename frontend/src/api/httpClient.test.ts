import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, extractErrorMessage, request } from './httpClient'

function mockFetch(status: number, body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }))
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('request', () => {
  it('builds the URL with query parameters and parses JSON', async () => {
    const fetchMock = mockFetch(200, { ok: true })

    await expect(request('/places/', { query: { q: 'Denver' } })).resolves.toEqual({ ok: true })
    expect(fetchMock).toHaveBeenCalledWith('/api/places/?q=Denver', expect.objectContaining({ method: 'GET' }))
  })

  it('sends JSON bodies', async () => {
    const fetchMock = mockFetch(200, {})

    await request('/trips/plan/', { method: 'POST', body: { a: 1 } })

    const [, init] = fetchMock.mock.calls[0]
    expect(init.body).toBe('{"a":1}')
    expect(init.headers).toEqual({ 'Content-Type': 'application/json' })
  })

  it('throws an ApiError with the server message', async () => {
    mockFetch(502, { detail: 'Weather service is unavailable: HTTP 503' })

    await expect(request('/trips/plan/')).rejects.toEqual(new ApiError('Weather service is unavailable: HTTP 503', 502))
  })

  it('reports network failures in plain language', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    await expect(request('/health/')).rejects.toMatchObject({ status: 0, message: expect.stringContaining('server') })
  })
})

describe('extractErrorMessage', () => {
  it('reads DRF field errors', () => {
    expect(extractErrorMessage({ departure_time: ['Departure time cannot be in the past.'] })).toBe(
      'Departure time: Departure time cannot be in the past.',
    )
  })

  it('prefers detail and non-field errors', () => {
    expect(extractErrorMessage({ detail: 'Not found.' })).toBe('Not found.')
    expect(extractErrorMessage({ non_field_errors: ['Bad input.'] })).toBe('Bad input.')
  })

  it('returns null for empty payloads', () => {
    expect(extractErrorMessage(null)).toBeNull()
    expect(extractErrorMessage({})).toBeNull()
  })
})
