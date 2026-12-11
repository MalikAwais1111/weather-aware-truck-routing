import type { ForecastWindow, PointForecast, TripPlan, TripPlanRequest } from '../types/trip'
import type { ForecastPointsResponseDto, TripPlanDto } from './dto'
import { request } from './httpClient'
import { toForecastWindow, toTripPlan, toTripPlanRequestDto, toTripRequestDto } from './mappers'

export async function requestForecastWindow(
  tripRequest: TripPlanRequest,
  signal?: AbortSignal,
): Promise<ForecastWindow> {
  const response = await request<ForecastPointsResponseDto>('/trips/forecast-points/', {
    method: 'POST',
    body: toTripRequestDto(tripRequest),
    signal,
  })
  return toForecastWindow(response)
}

export async function planTrip(
  tripRequest: TripPlanRequest,
  forecastWindow: ForecastWindow,
  forecasts: PointForecast[],
  signal?: AbortSignal,
): Promise<TripPlan> {
  const response = await request<TripPlanDto>('/trips/plan/', {
    method: 'POST',
    body: toTripPlanRequestDto(tripRequest, forecastWindow, forecasts),
    signal,
  })
  return toTripPlan(response)
}
