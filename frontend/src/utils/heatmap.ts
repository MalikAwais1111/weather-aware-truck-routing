import type { HeatmapMetric } from '../types/trip'
import { RISK_COLORS, riskLevelFromScore } from './risk'

export interface CellStyle {
  color: string
  opacity: number
}

export interface MetricScale {
  label: string
  unit: string
  max: number
  stops: string[]
}

const RISK_OPACITY = [0.16, 0.4, 0.5, 0.6, 0.7]

export const METRIC_SCALES: Record<Exclude<HeatmapMetric, 'risk'>, MetricScale> = {
  windMph: { label: 'Wind', unit: 'mph', max: 55, stops: ['#c7e9f1', '#41a6c4', '#225ea8', '#4a1486'] },
  rainInPerHr: { label: 'Rain', unit: 'in/hr', max: 1, stops: ['#c6dbef', '#4292c6', '#08519c', '#08306b'] },
  snowInPerHr: { label: 'Snow', unit: 'in/hr', max: 3, stops: ['#e9e3f5', '#9e9ac8', '#6a51a3', '#3f007d'] },
}

export const METRIC_LABELS: Record<HeatmapMetric, string> = {
  risk: 'Risk',
  windMph: 'Wind',
  rainInPerHr: 'Rain',
  snowInPerHr: 'Snow',
}

export function cellStyle(metric: HeatmapMetric, value: number | null | undefined): CellStyle | null {
  if (value === null || value === undefined) return null
  if (metric === 'risk') {
    const level = riskLevelFromScore(value)
    return { color: RISK_COLORS[level], opacity: RISK_OPACITY[Math.round(value)] }
  }
  if (value <= 0) return null
  const scale = METRIC_SCALES[metric]
  const ratio = Math.min(value / scale.max, 1)
  return { color: interpolateColor(scale.stops, ratio), opacity: 0.2 + 0.5 * ratio }
}

export function interpolateColor(stops: string[], ratio: number): string {
  const clamped = Math.min(Math.max(ratio, 0), 1)
  const position = clamped * (stops.length - 1)
  const index = Math.min(Math.floor(position), stops.length - 2)
  const local = position - index
  const [r1, g1, b1] = hexToRgb(stops[index])
  const [r2, g2, b2] = hexToRgb(stops[index + 1])
  return rgbToHex(r1 + (r2 - r1) * local, g1 + (g2 - g1) * local, b1 + (b2 - b1) * local)
}

function hexToRgb(hex: string): [number, number, number] {
  const value = Number.parseInt(hex.slice(1), 16)
  return [(value >> 16) & 255, (value >> 8) & 255, value & 255]
}

function rgbToHex(r: number, g: number, b: number): string {
  return `#${[r, g, b].map((channel) => Math.round(channel).toString(16).padStart(2, '0')).join('')}`
}
