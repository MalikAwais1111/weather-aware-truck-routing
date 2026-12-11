export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '/api').replace(/\/$/, '')

export const OPEN_METEO_BASE_URL = (import.meta.env.VITE_OPEN_METEO_BASE_URL ?? 'https://api.open-meteo.com').replace(
  /\/$/,
  '',
)

export const WEATHER_BATCH_SIZE = 50

export const WEATHER_PARALLEL_REQUESTS = 4

export const SAMPLE_INTERVALS = [10, 25, 50] as const

export const DEFAULT_LOAD_WEIGHT_LBS = 40_000

export const PLACE_SEARCH_MIN_LENGTH = 3

export const PLACE_SEARCH_DEBOUNCE_MS = 300
