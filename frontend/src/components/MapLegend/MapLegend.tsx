import type { HeatmapMetric } from '../../types/trip'
import { METRIC_SCALES } from '../../utils/heatmap'
import { RISK_COLORS, RISK_LABELS, RISK_LEVELS } from '../../utils/risk'
import styles from './MapLegend.module.css'

interface MapLegendProps {
  metric: HeatmapMetric
  showHeatmap: boolean
}

export function MapLegend({ metric, showHeatmap }: MapLegendProps) {
  const scale = metric === 'risk' ? null : METRIC_SCALES[metric]

  return (
    <aside className={styles.legend} aria-label="Map legend">
      <p className={styles.title}>Risk level</p>
      <ul className={styles.levels}>
        {RISK_LEVELS.map((level) => (
          <li key={level}>
            <span className={styles.swatch} style={{ background: RISK_COLORS[level] }} />
            {RISK_LABELS[level]}
          </li>
        ))}
      </ul>
      {showHeatmap && scale && (
        <div className={styles.scale}>
          <p className={styles.title}>
            {scale.label} ({scale.unit})
          </p>
          <span
            className={styles.gradient}
            style={{ background: `linear-gradient(90deg, ${scale.stops.join(', ')})` }}
          />
          <div className={styles.range}>
            <span>0</span>
            <span>{scale.max}+</span>
          </div>
        </div>
      )}
    </aside>
  )
}
