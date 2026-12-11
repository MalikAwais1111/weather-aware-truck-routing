import type { RiskLevel } from '../types/trip'

export const RISK_LEVELS: RiskLevel[] = ['low', 'moderate', 'high', 'severe', 'no_travel']

export const RISK_LABELS: Record<RiskLevel, string> = {
  low: 'Low',
  moderate: 'Moderate',
  high: 'High',
  severe: 'Severe',
  no_travel: 'No Travel',
}

export const RISK_COLORS: Record<RiskLevel, string> = {
  low: '#2f9e66',
  moderate: '#e3b505',
  high: '#ef7d22',
  severe: '#d7263d',
  no_travel: '#6a1b9a',
}

export const UNKNOWN_RISK_COLOR = '#94a3b8'

export function riskColor(level: RiskLevel | null): string {
  return level ? RISK_COLORS[level] : UNKNOWN_RISK_COLOR
}

export function riskLabel(level: RiskLevel | null): string {
  return level ? RISK_LABELS[level] : 'Unknown'
}

export function riskLevelFromScore(score: number): RiskLevel {
  return RISK_LEVELS[Math.min(Math.max(Math.round(score), 0), RISK_LEVELS.length - 1)]
}
