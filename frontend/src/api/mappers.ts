import type {
  Checkpoint,
  ForecastWindow,
  Heatmap,
  LatLon,
  PointForecast,
  RouteOption,
  TripPlan,
  TripPlanRequest,
} from '../types/trip'
import type {
  CheckpointDto,
  ForecastPointsResponseDto,
  HeatmapDto,
  OpenMeteoLocationDto,
  RouteOptionDto,
  TripPlanDto,
  TripPlanRequestDto,
  TripRequestDto,
} from './dto'

export function toTripRequestDto(request: TripPlanRequest): TripRequestDto {
  return {
    origin: request.origin,
    destination: request.destination,
    departure_time: request.departureTime,
    load_weight_lbs: request.loadWeightLbs,
    sample_interval_miles: request.sampleIntervalMiles,
  }
}

export function toTripPlanRequestDto(
  request: TripPlanRequest,
  forecastWindow: ForecastWindow,
  forecasts: PointForecast[],
): TripPlanRequestDto {
  return {
    ...toTripRequestDto(request),
    weather: {
      start_time: forecastWindow.startTime,
      points: forecasts.map((forecast) => ({
        lat: forecast.lat,
        lon: forecast.lon,
        wind_mph: forecast.windMph,
        rain_in_per_hr: forecast.rainInPerHr,
        snow_in_per_hr: forecast.snowInPerHr,
      })),
    },
  }
}

export function toForecastWindow(dto: ForecastPointsResponseDto): ForecastWindow {
  return { startTime: dto.start_time, endTime: dto.end_time, points: dto.points }
}

/**
 * Open-Meteo splits rain into large-scale `rain` and convective `showers`; a driver gets wet
 * either way, so they are added together.
 */
export function toPointForecast([lat, lon]: LatLon, dto: OpenMeteoLocationDto): PointForecast {
  const { hourly } = dto
  return {
    lat,
    lon,
    windMph: hourly.wind_speed_10m,
    rainInPerHr: hourly.rain.map((rain, hour) =>
      rain === null ? null : roundTo(rain + (hourly.showers[hour] ?? 0), 3),
    ),
    snowInPerHr: hourly.snowfall,
  }
}

function roundTo(value: number, digits: number): number {
  const factor = 10 ** digits
  return Math.round(value * factor) / factor
}

export function toTripPlan(dto: TripPlanDto): TripPlan {
  return {
    origin: dto.origin,
    destination: dto.destination,
    departureTime: dto.departure_time,
    loadWeightLbs: dto.load_weight_lbs,
    sampleIntervalMiles: dto.sample_interval_miles,
    recommendedRouteId: dto.recommended_route_id,
    recommendationReason: dto.recommendation_reason,
    advisory: dto.advisory,
    routes: dto.routes.map(toRouteOption),
    heatmap: toHeatmap(dto.heatmap),
  }
}

function toRouteOption(dto: RouteOptionDto): RouteOption {
  return {
    id: dto.id,
    label: dto.label,
    rank: dto.rank,
    isRecommended: dto.is_recommended,
    distanceMiles: dto.distance_miles,
    durationSeconds: dto.duration_seconds,
    departureTime: dto.departure_time,
    arrivalTime: dto.arrival_time,
    riskSummary: {
      maxLevel: dto.risk_summary.max_level,
      averageRisk: dto.risk_summary.average_risk,
      milesByLevel: dto.risk_summary.miles_by_level,
      unknownMiles: dto.risk_summary.unknown_miles,
    },
    checkpoints: dto.checkpoints.map(toCheckpoint),
    segments: dto.segments.map((segment) => ({
      startMile: segment.start_mile,
      endMile: segment.end_mile,
      riskLevel: segment.risk_level,
      coordinates: segment.coordinates,
    })),
  }
}

function toCheckpoint(dto: CheckpointDto): Checkpoint {
  return {
    mile: dto.mile,
    lat: dto.lat,
    lon: dto.lon,
    eta: dto.eta,
    weather: dto.weather && {
      windMph: dto.weather.wind_mph,
      rainInPerHr: dto.weather.rain_in_per_hr,
      snowInPerHr: dto.weather.snow_in_per_hr,
    },
    riskLevel: dto.risk_level,
    riskReasons: dto.risk_reasons,
  }
}

function toHeatmap(dto: HeatmapDto): Heatmap {
  return {
    startTime: dto.start_time,
    hours: dto.hours,
    cellSize: dto.cell_size,
    cells: dto.cells.map((cell) => ({
      lat: cell.lat,
      lon: cell.lon,
      risk: cell.risk,
      windMph: cell.wind_mph,
      rainInPerHr: cell.rain_in_per_hr,
      snowInPerHr: cell.snow_in_per_hr,
    })),
  }
}
