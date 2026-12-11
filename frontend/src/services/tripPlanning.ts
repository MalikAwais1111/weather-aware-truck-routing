import { planTrip, requestForecastWindow } from '../api/tripsApi'
import { fetchPointForecasts } from '../api/weatherApi'
import type { TripPlan, TripPlanRequest, TripPlanStage } from '../types/trip'

interface PlanTripOptions {
  onStage?: (stage: TripPlanStage) => void
  signal?: AbortSignal
}

/**
 * Plans a trip in three steps: the backend lays out the routes and lists the weather points it
 * needs, the browser downloads those forecasts, and the backend scores the routes with them.
 */
export async function planTripWithForecasts(
  tripRequest: TripPlanRequest,
  { onStage, signal }: PlanTripOptions = {},
): Promise<TripPlan> {
  onStage?.('routes')
  const forecastWindow = await requestForecastWindow(tripRequest, signal)
  onStage?.('weather')
  const forecasts = await fetchPointForecasts(forecastWindow, signal)
  onStage?.('scoring')
  return planTrip(tripRequest, forecastWindow, forecasts, signal)
}
