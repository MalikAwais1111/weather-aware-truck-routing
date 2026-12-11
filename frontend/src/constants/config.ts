export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '/api').replace(/\/$/, '')

export const SAMPLE_INTERVALS = [10, 25, 50] as const

export const DEFAULT_LOAD_WEIGHT_LBS = 40_000

export const PLACE_SEARCH_MIN_LENGTH = 3

export const PLACE_SEARCH_DEBOUNCE_MS = 300
