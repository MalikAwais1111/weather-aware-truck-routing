import type { Place } from '../types/place'
import type { PlaceSearchResponseDto } from './dto'
import { request } from './httpClient'

export async function searchPlaces(query: string, signal?: AbortSignal): Promise<Place[]> {
  const response = await request<PlaceSearchResponseDto>('/places/', { query: { q: query }, signal })
  return response.results
}
