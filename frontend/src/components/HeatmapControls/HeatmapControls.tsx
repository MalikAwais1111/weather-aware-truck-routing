import { useId } from 'react'

import type { HeatmapMetric } from '../../types/trip'
import { addHours } from '../../utils/datetime'
import { formatDateTime } from '../../utils/format'
import { METRIC_LABELS } from '../../utils/heatmap'
import styles from './HeatmapControls.module.css'

const METRICS = Object.keys(METRIC_LABELS) as HeatmapMetric[]

interface HeatmapControlsProps {
  startTime: string
  hours: number
  hourIndex: number
  onHourChange: (hour: number) => void
  metric: HeatmapMetric
  onMetricChange: (metric: HeatmapMetric) => void
  visible: boolean
  onVisibleChange: (visible: boolean) => void
}

export function HeatmapControls({
  startTime,
  hours,
  hourIndex,
  onHourChange,
  metric,
  onMetricChange,
  visible,
  onVisibleChange,
}: HeatmapControlsProps) {
  const sliderId = useId()
  const timeLabel = formatDateTime(addHours(startTime, hourIndex).toISOString())

  return (
    <section className={styles.panel} aria-label="Weather heatmap">
      <div className={styles.header}>
        <label className={styles.toggle}>
          <input type="checkbox" checked={visible} onChange={(event) => onVisibleChange(event.target.checked)} />
          <span>Weather heatmap</span>
        </label>
        <div className={styles.metrics} role="group" aria-label="Heatmap layer">
          {METRICS.map((option) => (
            <button
              key={option}
              type="button"
              className={styles.metric}
              aria-pressed={metric === option}
              onClick={() => onMetricChange(option)}
              disabled={!visible}
            >
              {METRIC_LABELS[option]}
            </button>
          ))}
        </div>
      </div>

      <div className={styles.sliderRow}>
        <label htmlFor={sliderId} className={styles.time}>
          <strong>+{hourIndex}h</strong> {timeLabel}
        </label>
        <input
          id={sliderId}
          className={styles.slider}
          type="range"
          min={0}
          max={hours}
          step={1}
          value={hourIndex}
          onChange={(event) => onHourChange(Number(event.target.value))}
          disabled={!visible}
          aria-valuetext={`${hourIndex} hours after departure, ${timeLabel}`}
        />
        <div className={styles.scale} aria-hidden="true">
          <span>Departure</span>
          <span>+{hours / 2}h</span>
          <span>+{hours}h</span>
        </div>
      </div>
    </section>
  )
}
