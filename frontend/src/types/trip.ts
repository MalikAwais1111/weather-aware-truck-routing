import type { SAMPLE_INTERVALS } from '../constants/config'
import type { Place } from './place'

export type RiskLevel = 'low' | 'moderate' | 'high' | 'severe' | 'no_travel'

export type SampleInterval = (typeof SAMPLE_INTERVALS)[number]

export type LatLon = [number, number]

export interface TripPlanRequest {
  origin: Place
  destination: Place
  departureTime: string
  loadWeightLbs: number
  sampleIntervalMiles: SampleInterval
}

export interface ForecastWindow {
  startTime: string
  endTime: string
  points: LatLon[]
}

export interface PointForecast {
  lat: number
  lon: number
  windMph: (number | null)[]
  rainInPerHr: (number | null)[]
  snowInPerHr: (number | null)[]
}

export type TripPlanStage = 'routes' | 'weather' | 'scoring'

export interface Weather {
  windMph: number
  rainInPerHr: number
  snowInPerHr: number
}

export interface Checkpoint {
  mile: number
  lat: number
  lon: number
  eta: string
  weather: Weather | null
  riskLevel: RiskLevel | null
  riskReasons: string[]
}

export interface RouteSegment {
  startMile: number
  endMile: number
  riskLevel: RiskLevel | null
  coordinates: LatLon[]
}

export interface RiskSummary {
  maxLevel: RiskLevel | null
  averageRisk: number | null
  milesByLevel: Record<RiskLevel, number>
  unknownMiles: number
}

export interface RouteOption {
  id: string
  label: string
  rank: number
  isRecommended: boolean
  distanceMiles: number
  durationSeconds: number
  departureTime: string
  arrivalTime: string
  riskSummary: RiskSummary
  checkpoints: Checkpoint[]
  segments: RouteSegment[]
}

export interface HeatmapCell {
  lat: number
  lon: number
  risk: (number | null)[]
  windMph: (number | null)[]
  rainInPerHr: (number | null)[]
  snowInPerHr: (number | null)[]
}

export interface Heatmap {
  startTime: string
  hours: number
  cellSize: { lat: number; lon: number }
  cells: HeatmapCell[]
}

export type HeatmapMetric = 'risk' | 'windMph' | 'rainInPerHr' | 'snowInPerHr'

export interface TripPlan {
  origin: Place
  destination: Place
  departureTime: string
  loadWeightLbs: number
  sampleIntervalMiles: SampleInterval
  recommendedRouteId: string
  recommendationReason: string
  advisory: string | null
  routes: RouteOption[]
  heatmap: Heatmap
}
