import { OPEN_METEO_BASE_URL, WEATHER_BATCH_SIZE, WEATHER_PARALLEL_REQUESTS } from '../constants/config'
import type { ForecastWindow, LatLon, PointForecast } from '../types/trip'
import type { OpenMeteoLocationDto } from './dto'
import { ApiError, fetchJson } from './httpClient'
import { toPointForecast } from './mappers'

const HOURLY_VARIABLES = 'wind_speed_10m,rain,showers,snowfall'
const RETRY_DELAYS_MS = [500, 1500]
const CACHE_TTL_MS = 15 * 60 * 1000

const forecastCache = new Map<string, { forecast: PointForecast; expiresAt: number }>()

/**
 * Hourly forecasts for every point in the forecast window, in the same order.
 *
 * The browser calls Open-Meteo itself so each visitor draws on their own free quota instead of
 * the backend's shared one. Forecasts are kept for a few minutes, so planning the same corridor
 * again with another load or checkpoint interval only downloads the points it has not seen.
 */
export async function fetchPointForecasts(
  forecastWindow: ForecastWindow,
  signal?: AbortSignal,
): Promise<PointForecast[]> {
  const now = Date.now()
  for (const [key, entry] of forecastCache) {
    if (entry.expiresAt <= now) forecastCache.delete(key)
  }

  const keyOf = ([lat, lon]: LatLon) => `${lat},${lon},${forecastWindow.startTime},${forecastWindow.endTime}`
  const missing = forecastWindow.points.filter((point) => !forecastCache.has(keyOf(point)))
  const batches: LatLon[][] = []
  for (let index = 0; index < missing.length; index += WEATHER_BATCH_SIZE) {
    batches.push(missing.slice(index, index + WEATHER_BATCH_SIZE))
  }

  let next = 0
  const worker = async () => {
    while (next < batches.length) {
      const batch = batches[next++]
      const forecasts = await fetchBatchWithRetry(batch, forecastWindow, signal)
      batch.forEach((point, index) => {
        forecastCache.set(keyOf(point), { forecast: forecasts[index], expiresAt: now + CACHE_TTL_MS })
      })
    }
  }
  await Promise.all(Array.from({ length: Math.min(WEATHER_PARALLEL_REQUESTS, batches.length) }, worker))
  return forecastWindow.points.map((point) => forecastCache.get(keyOf(point))!.forecast)
}

async function fetchBatchWithRetry(
  points: LatLon[],
  forecastWindow: ForecastWindow,
  signal?: AbortSignal,
): Promise<PointForecast[]> {
  for (let attempt = 0; ; attempt++) {
    try {
      return await fetchBatch(points, forecastWindow, signal)
    } catch (error) {
      const retryable = error instanceof ApiError && (error.status === 0 || error.status >= 500)
      if (!retryable || attempt >= RETRY_DELAYS_MS.length) throw error
      await new Promise((resolve) => setTimeout(resolve, RETRY_DELAYS_MS[attempt]))
    }
  }
}

async function fetchBatch(
  points: LatLon[],
  forecastWindow: ForecastWindow,
  signal?: AbortSignal,
): Promise<PointForecast[]> {
  let payload: OpenMeteoLocationDto | OpenMeteoLocationDto[]
  try {
    payload = await fetchJson(`${OPEN_METEO_BASE_URL}/v1/forecast`, {
      signal,
      query: {
        latitude: points.map(([lat]) => lat.toFixed(2)).join(','),
        longitude: points.map(([, lon]) => lon.toFixed(2)).join(','),
        hourly: HOURLY_VARIABLES,
        wind_speed_unit: 'mph',
        precipitation_unit: 'inch',
        timezone: 'GMT',
        start_hour: toOpenMeteoHour(forecastWindow.startTime),
        end_hour: toOpenMeteoHour(forecastWindow.endTime),
      },
    })
  } catch (error) {
    if (error instanceof ApiError) throw new ApiError(weatherErrorMessage(error), error.status)
    throw error
  }

  const locations = Array.isArray(payload) ? payload : [payload]
  if (locations.length !== points.length) {
    throw new ApiError('The weather service did not return a forecast for every point.', 502)
  }
  return locations.map((location, index) => toPointForecast(points[index], location))
}

function toOpenMeteoHour(isoTime: string): string {
  return new Date(isoTime).toISOString().slice(0, 16)
}

function weatherErrorMessage(error: ApiError): string {
  if (error.status === 429) return `The weather service's free limit for your network was reached. ${error.message}`
  if (error.status === 0) return 'Could not reach the weather service. Check your connection and try again.'
  return `The weather service is unavailable: ${error.message}`
}
