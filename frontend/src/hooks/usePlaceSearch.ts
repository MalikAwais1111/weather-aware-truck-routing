import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { searchPlaces } from '../api/placesApi'
import { PLACE_SEARCH_DEBOUNCE_MS, PLACE_SEARCH_MIN_LENGTH } from '../constants/config'
import { useDebouncedValue } from './useDebouncedValue'

export function usePlaceSearch(query: string) {
  const debouncedQuery = useDebouncedValue(query.trim(), PLACE_SEARCH_DEBOUNCE_MS)
  const enabled = debouncedQuery.length >= PLACE_SEARCH_MIN_LENGTH

  const result = useQuery({
    queryKey: ['places', debouncedQuery],
    queryFn: ({ signal }) => searchPlaces(debouncedQuery, signal),
    enabled,
    staleTime: 5 * 60 * 1000,
    placeholderData: keepPreviousData,
  })

  return {
    places: enabled ? (result.data ?? []) : [],
    isSearching: enabled && result.isFetching,
    error: result.error,
  }
}
