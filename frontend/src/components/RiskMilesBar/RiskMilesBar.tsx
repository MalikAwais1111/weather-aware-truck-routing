import type { RiskSummary } from '../../types/trip'
import { formatMiles } from '../../utils/format'
import { RISK_LABELS, RISK_LEVELS, UNKNOWN_RISK_COLOR, riskColor } from '../../utils/risk'
import styles from './RiskMilesBar.module.css'

interface RiskMilesBarProps {
  summary: RiskSummary
}

export function RiskMilesBar({ summary }: RiskMilesBarProps) {
  const parts = [
    ...RISK_LEVELS.map((level) => ({
      key: level,
      label: RISK_LABELS[level],
      color: riskColor(level),
      miles: summary.milesByLevel[level],
    })),
    { key: 'unknown', label: 'Unknown', color: UNKNOWN_RISK_COLOR, miles: summary.unknownMiles },
  ].filter((part) => part.miles > 0)
  const total = parts.reduce((sum, part) => sum + part.miles, 0)
  const description = parts.map((part) => `${part.label} ${formatMiles(part.miles)}`).join(', ')

  return (
    <div className={styles.bar} role="img" aria-label={`Miles by risk level: ${description}`}>
      {parts.map((part) => (
        <span
          key={part.key}
          className={styles.part}
          style={{ flexGrow: part.miles / total, background: part.color }}
          title={`${part.label}: ${formatMiles(part.miles)}`}
        />
      ))}
    </div>
  )
}
