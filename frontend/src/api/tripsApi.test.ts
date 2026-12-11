import { afterEach, describe, expect, it, vi } from 'vitest'

import type { TripPlanDto } from './dto'
import { planTrip, requestForecastWindow } from './tripsApi'

const responseBody: TripPlanDto = {
  origin: { label: 'Chicago', lat: 41.88, lon: -87.63 },
  destination: { label: 'Denver', lat: 39.74, lon: -104.99 },
  departure_time: '2026-12-10T15:00:00Z',
  load_weight_lbs: 42000,
  sample_interval_miles: 25,
  recommended_route_id: 'route-2',
  recommendation_reason: 'Route B has the fewest Severe miles.',
  advisory: null,
  routes: [
    {
      id: 'route-2',
      label: 'Route B',
      rank: 1,
      is_recommended: true,
      distance_miles: 1000,
      duration_seconds: 60000,
      departure_time: '2026-12-10T15:00:00Z',
      arrival_time: '2026-12-11T07:40:00Z',
      risk_summary: {
        max_level: 'moderate',
        average_risk: 0.1,
        miles_by_level: { low: 900, moderate: 100, high: 0, severe: 0, no_travel: 0 },
        unknown_miles: 0,
      },
      checkpoints: [
        {
          mile: 0,
          lat: 41.88,
          lon: -87.63,
          eta: '2026-12-10T15:00:00Z',
          weather: { wind_mph: 27, rain_in_per_hr: 0.01, snow_in_per_hr: 0 },
          risk_level: 'moderate',
          risk_score: 1,
          risk_reasons: ['Wind 27 mph'],
        },
      ],
      segments: [{ start_mile: 0, end_mile: 25, risk_level: 'moderate', coordinates: [[41.88, -87.63]] }],
    },
  ],
  heatmap: {
    start_time: '2026-12-10T15:00:00Z',
    hours: 48,
    cell_size: { lat: 0.5, lon: 0.6 },
    cells: [{ lat: 41, lon: -88, risk: [0], wind_mph: [10], rain_in_per_hr: [0], snow_in_per_hr: [0] }],
  },
}

afterEach(() => {
  vi.unstubAllGlobals()
})

const tripRequest = {
  origin: responseBody.origin,
  destination: responseBody.destination,
  departureTime: '2026-12-10T15:00:00.000Z',
  loadWeightLbs: 42000,
  sampleIntervalMiles: 25,
} as const

const tripRequestDto = {
  origin: responseBody.origin,
  destination: responseBody.destination,
  departure_time: '2026-12-10T15:00:00.000Z',
  load_weight_lbs: 42000,
  sample_interval_miles: 25,
}

function mockFetch(body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status: 200 }))
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('requestForecastWindow', () => {
  it('sends the trip and returns the forecast forecastWindow', async () => {
    const fetchMock = mockFetch({
      start_time: '2026-12-10T15:00:00Z',
      end_time: '2026-12-12T17:00:00Z',
      points: [[41.9, -87.65]],
    })

    const forecastWindow = await requestForecastWindow(tripRequest)

    expect(fetchMock.mock.calls[0][0]).toBe('/api/trips/forecast-points/')
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual(tripRequestDto)
    expect(forecastWindow).toEqual({
      startTime: '2026-12-10T15:00:00Z',
      endTime: '2026-12-12T17:00:00Z',
      points: [[41.9, -87.65]],
    })
  })
})

describe('planTrip', () => {
  it('sends the trip with its forecasts and returns a camelCase plan', async () => {
    const fetchMock = mockFetch(responseBody)
    const forecastWindow = { startTime: '2026-12-10T15:00:00Z', endTime: '2026-12-10T16:00:00Z', points: [] }
    const forecast = { lat: 41.9, lon: -87.65, windMph: [27], rainInPerHr: [0.01], snowInPerHr: [0] }

    const plan = await planTrip(tripRequest, forecastWindow, [forecast])

    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      ...tripRequestDto,
      weather: {
        start_time: '2026-12-10T15:00:00Z',
        points: [{ lat: 41.9, lon: -87.65, wind_mph: [27], rain_in_per_hr: [0.01], snow_in_per_hr: [0] }],
      },
    })
    expect(plan.recommendedRouteId).toBe('route-2')
    expect(plan.routes[0].riskSummary.milesByLevel.moderate).toBe(100)
    expect(plan.routes[0].checkpoints[0].weather).toEqual({ windMph: 27, rainInPerHr: 0.01, snowInPerHr: 0 })
    expect(plan.routes[0].segments[0].riskLevel).toBe('moderate')
    expect(plan.heatmap.cells[0].windMph).toEqual([10])
  })
})
