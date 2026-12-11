import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'

import { planTripWithForecasts } from '../services/tripPlanning'
import type { TripPlanRequest, TripPlanStage } from '../types/trip'

export function useTripPlan() {
  const [stage, setStage] = useState<TripPlanStage | null>(null)
  const mutation = useMutation({
    mutationFn: (tripRequest: TripPlanRequest) => planTripWithForecasts(tripRequest, { onStage: setStage }),
    onSettled: () => setStage(null),
  })
  return { ...mutation, stage }
}
