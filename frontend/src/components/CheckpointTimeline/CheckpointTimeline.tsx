import type { Checkpoint } from '../../types/trip'
import { riskColor } from '../../utils/risk'
import { CheckpointDetails } from '../CheckpointDetails'
import styles from './CheckpointTimeline.module.css'

interface CheckpointTimelineProps {
  routeLabel: string
  checkpoints: Checkpoint[]
}

export function CheckpointTimeline({ routeLabel, checkpoints }: CheckpointTimelineProps) {
  return (
    <section aria-label={`${routeLabel} checkpoints`}>
      <h2 className={styles.heading}>
        {routeLabel} checkpoints <span className={styles.count}>{checkpoints.length}</span>
      </h2>
      <ol className={styles.timeline}>
        {checkpoints.map((checkpoint) => (
          <li
            key={checkpoint.mile}
            className={styles.item}
            style={{ borderLeftColor: riskColor(checkpoint.riskLevel) }}
          >
            <CheckpointDetails checkpoint={checkpoint} />
          </li>
        ))}
      </ol>
    </section>
  )
}
