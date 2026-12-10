import { useMutation } from '@tanstack/react-query'

import { planTrip } from '../api/tripsApi'

export function useTripPlan() {
  return useMutation({ mutationFn: planTrip })
}
