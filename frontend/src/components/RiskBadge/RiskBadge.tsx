import type { CSSProperties } from 'react'

import type { RiskLevel } from '../../types/trip'
import { riskColor, riskLabel } from '../../utils/risk'
import styles from './RiskBadge.module.css'

interface RiskBadgeProps {
  level: RiskLevel | null
}

export function RiskBadge({ level }: RiskBadgeProps) {
  return (
    <span className={styles.badge} style={{ '--risk-color': riskColor(level) } as CSSProperties}>
      {riskLabel(level)}
    </span>
  )
}
