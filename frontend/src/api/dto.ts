import type { Place } from '../types/place'
import type { LatLon, RiskLevel, SampleInterval } from '../types/trip'

export interface PlaceSearchResponseDto {
  results: Place[]
}

export interface TripRequestDto {
  origin: Place
  destination: Place
  departure_time: string
  load_weight_lbs: number
  sample_interval_miles: SampleInterval
}

export interface ForecastPointsResponseDto {
  start_time: string
  end_time: string
  points: LatLon[]
}

export interface PointForecastDto {
  lat: number
  lon: number
  wind_mph: (number | null)[]
  rain_in_per_hr: (number | null)[]
  snow_in_per_hr: (number | null)[]
}

export interface TripPlanRequestDto extends TripRequestDto {
  weather: {
    start_time: string
    points: PointForecastDto[]
  }
}

export interface OpenMeteoLocationDto {
  hourly: {
    time: string[]
    wind_speed_10m: (number | null)[]
    rain: (number | null)[]
    showers: (number | null)[]
    snowfall: (number | null)[]
  }
}

export interface CheckpointDto {
  mile: number
  lat: number
  lon: number
  eta: string
  weather: { wind_mph: number; rain_in_per_hr: number; snow_in_per_hr: number } | null
  risk_level: RiskLevel | null
  risk_score: number | null
  risk_reasons: string[]
}

export interface RouteSegmentDto {
  start_mile: number
  end_mile: number
  risk_level: RiskLevel | null
  coordinates: LatLon[]
}

export interface RouteOptionDto {
  id: string
  label: string
  rank: number
  is_recommended: boolean
  distance_miles: number
  duration_seconds: number
  departure_time: string
  arrival_time: string
  risk_summary: {
    max_level: RiskLevel | null
    average_risk: number | null
    miles_by_level: Record<RiskLevel, number>
    unknown_miles: number
  }
  checkpoints: CheckpointDto[]
  segments: RouteSegmentDto[]
}

export interface HeatmapDto {
  start_time: string
  hours: number
  cell_size: { lat: number; lon: number }
  cells: {
    lat: number
    lon: number
    risk: (number | null)[]
    wind_mph: (number | null)[]
    rain_in_per_hr: (number | null)[]
    snow_in_per_hr: (number | null)[]
  }[]
}

export interface TripPlanDto {
  origin: Place
  destination: Place
  departure_time: string
  load_weight_lbs: number
  sample_interval_miles: SampleInterval
  recommended_route_id: string
  recommendation_reason: string
  advisory: string | null
  routes: RouteOptionDto[]
  heatmap: HeatmapDto
}
