import type { Checkpoint } from '../../types/trip'
import { formatDateTime, formatDecimal } from '../../utils/format'
import { RiskBadge } from '../RiskBadge'
import styles from './CheckpointDetails.module.css'

interface CheckpointDetailsProps {
  checkpoint: Checkpoint
}

export function CheckpointDetails({ checkpoint }: CheckpointDetailsProps) {
  const { weather } = checkpoint

  return (
    <div className={styles.details}>
      <div className={styles.header}>
        <strong>Mile {Math.round(checkpoint.mile)}</strong>
        <RiskBadge level={checkpoint.riskLevel} />
      </div>
      <p className={styles.eta}>ETA {formatDateTime(checkpoint.eta)}</p>
      {weather ? (
        <ul className={styles.weather}>
          <li>Wind {formatDecimal(weather.windMph, 0)} mph</li>
          <li>Rain {formatDecimal(weather.rainInPerHr, 2)} in/hr</li>
          <li>Snow {formatDecimal(weather.snowInPerHr, 2)} in/hr</li>
        </ul>
      ) : (
        <p className={styles.muted}>No forecast available for this time.</p>
      )}
      {checkpoint.riskReasons.length > 0 && <p className={styles.reasons}>{checkpoint.riskReasons.join(' · ')}</p>}
    </div>
  )
}
