import type { RouteOption } from '../../types/trip'
import { formatDateTime, formatDuration, formatMiles } from '../../utils/format'
import { RiskBadge } from '../RiskBadge'
import { RiskMilesBar } from '../RiskMilesBar'
import styles from './RouteCard.module.css'

interface RouteCardProps {
  route: RouteOption
  isSelected: boolean
  onSelect: (routeId: string) => void
}

export function RouteCard({ route, isSelected, onSelect }: RouteCardProps) {
  const { riskSummary } = route
  const severeMiles = riskSummary.milesByLevel.severe + riskSummary.milesByLevel.no_travel

  return (
    <button type="button" className={styles.card} aria-pressed={isSelected} onClick={() => onSelect(route.id)}>
      <div className={styles.header}>
        <span className={styles.title}>{route.label}</span>
        {route.isRecommended && <span className={styles.recommended}>Recommended</span>}
        <span className={styles.badge}>
          <RiskBadge level={riskSummary.maxLevel} />
        </span>
      </div>

      <dl className={styles.stats}>
        <div>
          <dt>Distance</dt>
          <dd>{formatMiles(route.distanceMiles)}</dd>
        </div>
        <div>
          <dt>Drive time</dt>
          <dd>{formatDuration(route.durationSeconds)}</dd>
        </div>
        <div>
          <dt>Arrives</dt>
          <dd>{formatDateTime(route.arrivalTime)}</dd>
        </div>
      </dl>

      <RiskMilesBar summary={riskSummary} />

      <dl className={styles.risk}>
        <div>
          <dt>Severe+</dt>
          <dd>{formatMiles(severeMiles)}</dd>
        </div>
        <div>
          <dt>High</dt>
          <dd>{formatMiles(riskSummary.milesByLevel.high)}</dd>
        </div>
        <div>
          <dt>Avg risk</dt>
          <dd>{riskSummary.averageRisk === null ? '—' : `${riskSummary.averageRisk.toFixed(2)} / 4`}</dd>
        </div>
      </dl>
    </button>
  )
}
