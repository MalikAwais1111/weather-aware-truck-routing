import { describe, expect, it, vi } from 'vitest'

import { planTrip, requestForecastWindow } from '../api/tripsApi'
import { fetchPointForecasts } from '../api/weatherApi'
import { makePlan } from '../test/fixtures'
import type { ForecastWindow } from '../types/trip'
import { planTripWithForecasts } from './tripPlanning'

vi.mock('../api/tripsApi')
vi.mock('../api/weatherApi')

const tripRequest = {
  origin: { label: 'Chicago', lat: 41.88, lon: -87.63 },
  destination: { label: 'Denver', lat: 39.74, lon: -104.99 },
  departureTime: '2026-12-10T15:00:00.000Z',
  loadWeightLbs: 42000,
  sampleIntervalMiles: 25,
} as const

describe('planTripWithForecasts', () => {
  it('fetches the forecasts the backend asks for and sends them back for scoring', async () => {
    const forecastWindow: ForecastWindow = {
      startTime: '2026-12-10T15:00:00Z',
      endTime: '2026-12-12T17:00:00Z',
      points: [[41.9, -87.65]],
    }
    const forecasts = [{ lat: 41.9, lon: -87.65, windMph: [10], rainInPerHr: [0], snowInPerHr: [0] }]
    const plan = makePlan()
    vi.mocked(requestForecastWindow).mockResolvedValue(forecastWindow)
    vi.mocked(fetchPointForecasts).mockResolvedValue(forecasts)
    vi.mocked(planTrip).mockResolvedValue(plan)
    const onStage = vi.fn()

    await expect(planTripWithForecasts(tripRequest, { onStage })).resolves.toBe(plan)

    expect(fetchPointForecasts).toHaveBeenCalledWith(forecastWindow, undefined)
    expect(planTrip).toHaveBeenCalledWith(tripRequest, forecastWindow, forecasts, undefined)
    expect(onStage.mock.calls.map(([stage]) => stage)).toEqual(['routes', 'weather', 'scoring'])
  })
})
