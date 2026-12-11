import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { LatLon } from '../types/trip'
import type { OpenMeteoLocationDto } from './dto'

let fetchPointForecasts: typeof import('./weatherApi').fetchPointForecasts

beforeEach(async () => {
  vi.resetModules()
  ;({ fetchPointForecasts } = await import('./weatherApi'))
})

function location(wind: number): OpenMeteoLocationDto {
  return {
    hourly: {
      time: ['2026-12-10T15:00', '2026-12-10T16:00'],
      wind_speed_10m: [wind, wind + 1],
      rain: [0.1, null],
      showers: [0.2, 0.3],
      snowfall: [0, 0.5],
    },
  }
}

function forecastWindowFor(points: LatLon[]) {
  return { startTime: '2026-12-10T15:00:00Z', endTime: '2026-12-10T16:00:00Z', points }
}

function respondPerPoint() {
  const fetchMock = vi.fn(async (url: string) => {
    const latitudes = new URL(url).searchParams.get('latitude')!.split(',')
    const body = latitudes.length === 1 ? location(Number(latitudes[0])) : latitudes.map((lat) => location(Number(lat)))
    return new Response(JSON.stringify(body), { status: 200 })
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('fetchPointForecasts', () => {
  it('asks Open-Meteo for the forecast window in US units', async () => {
    const fetchMock = respondPerPoint()

    await fetchPointForecasts(forecastWindowFor([[41.9, -87.65]]))

    const params = new URL(fetchMock.mock.calls[0][0]).searchParams
    expect(params.get('latitude')).toBe('41.90')
    expect(params.get('longitude')).toBe('-87.65')
    expect(params.get('wind_speed_unit')).toBe('mph')
    expect(params.get('precipitation_unit')).toBe('inch')
    expect(params.get('start_hour')).toBe('2026-12-10T15:00')
    expect(params.get('end_hour')).toBe('2026-12-10T16:00')
  })

  it('keeps the requested coordinates and adds showers to rain', async () => {
    respondPerPoint()

    const [forecast] = await fetchPointForecasts(forecastWindowFor([[41.9, -87.65]]))

    expect(forecast).toEqual({
      lat: 41.9,
      lon: -87.65,
      windMph: [41.9, 42.9],
      rainInPerHr: [0.3, null],
      snowInPerHr: [0, 0.5],
    })
  })

  it('splits large requests into batches and preserves the order', async () => {
    const fetchMock = respondPerPoint()
    const points: LatLon[] = Array.from({ length: 120 }, (_, index) => [index, -100])

    const forecasts = await fetchPointForecasts(forecastWindowFor(points))

    expect(fetchMock).toHaveBeenCalledTimes(3)
    expect(forecasts.map((forecast) => forecast.lat)).toEqual(points.map(([lat]) => lat))
  })

  it('only downloads points it has not fetched recently', async () => {
    const fetchMock = respondPerPoint()

    await fetchPointForecasts(forecastWindowFor([[41.9, -87.65]]))
    const forecasts = await fetchPointForecasts(
      forecastWindowFor([
        [41.9, -87.65],
        [40.5, -90.1],
      ]),
    )

    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(new URL(fetchMock.mock.calls[1][0]).searchParams.get('latitude')).toBe('40.50')
    expect(forecasts.map((forecast) => forecast.lat)).toEqual([41.9, 40.5])
  })

  it('retries a batch after a dropped connection', async () => {
    const fetchMock = respondPerPoint()
    fetchMock.mockRejectedValueOnce(new TypeError('Failed to fetch'))

    const [forecast] = await fetchPointForecasts(forecastWindowFor([[41.9, -87.65]]))

    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(forecast.lat).toBe(41.9)
  })

  it('explains rate limits in plain language without retrying', async () => {
    const reason = 'Minutely API request limit exceeded. Please try again in one minute.'
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: true, reason }), { status: 429 }))
    vi.stubGlobal('fetch', fetchMock)

    await expect(fetchPointForecasts(forecastWindowFor([[41.9, -87.65]]))).rejects.toMatchObject({
      status: 429,
      message: `The weather service's free limit for your network was reached. ${reason}`,
    })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})
