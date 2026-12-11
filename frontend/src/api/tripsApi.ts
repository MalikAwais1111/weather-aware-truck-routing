import type { TripPlan, TripPlanRequest } from '../types/trip'
import type { TripPlanDto } from './dto'
import { request } from './httpClient'
import { toTripPlan, toTripPlanRequestDto } from './mappers'

export async function planTrip(tripRequest: TripPlanRequest): Promise<TripPlan> {
  const response = await request<TripPlanDto>('/trips/plan/', {
    method: 'POST',
    body: toTripPlanRequestDto(tripRequest),
  })
  return toTripPlan(response)
}
