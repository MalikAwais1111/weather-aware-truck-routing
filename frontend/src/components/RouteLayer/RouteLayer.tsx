import { memo, useMemo } from 'react'
import { Polyline, Tooltip } from 'react-leaflet'

import type { RouteOption } from '../../types/trip'
import { formatDateTime, formatDuration, formatMiles } from '../../utils/format'
import { riskColor, riskLabel } from '../../utils/risk'
import styles from './RouteLayer.module.css'

interface RouteLayerProps {
  route: RouteOption
  isSelected: boolean
  onSelect: (routeId: string) => void
}

const INACTIVE_STYLE = { color: '#475569', weight: 5, opacity: 0.5 }
const CASING_STYLE = { color: '#0f172a', weight: 10, opacity: 0.35 }

function RouteLayerComponent({ route, isSelected, onSelect }: RouteLayerProps) {
  const path = useMemo(() => route.segments.flatMap((segment) => segment.coordinates), [route])
  const eventHandlers = useMemo(() => ({ click: () => onSelect(route.id) }), [onSelect, route.id])

  const summary = (
    <Tooltip sticky>
      <div className={styles.tooltip}>
        <strong>
          {route.label}
          {route.isRecommended && ' · Recommended'}
        </strong>
        <span>
          {formatMiles(route.distanceMiles)} · {formatDuration(route.durationSeconds)}
        </span>
        <span>Arrives {formatDateTime(route.arrivalTime)}</span>
        <span>Worst conditions: {riskLabel(route.riskSummary.maxLevel)}</span>
      </div>
    </Tooltip>
  )

  if (!isSelected) {
    return (
      <Polyline positions={path} pathOptions={INACTIVE_STYLE} eventHandlers={eventHandlers}>
        {summary}
      </Polyline>
    )
  }

  return (
    <>
      <Polyline positions={path} pathOptions={CASING_STYLE}>
        {summary}
      </Polyline>
      {route.segments.map((segment) => (
        <Polyline
          key={segment.startMile}
          positions={segment.coordinates}
          pathOptions={{ color: riskColor(segment.riskLevel), weight: 6, opacity: 1 }}
          interactive={false}
        />
      ))}
    </>
  )
}

export const RouteLayer = memo(RouteLayerComponent)
