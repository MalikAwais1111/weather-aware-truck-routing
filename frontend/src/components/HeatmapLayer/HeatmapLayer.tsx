import L from 'leaflet'
import { useEffect, useRef } from 'react'
import { useMap } from 'react-leaflet'

import { useHeatmapRenderer } from '../../hooks/useHeatmapRenderer'
import type { Heatmap, HeatmapMetric } from '../../types/trip'
import { cellStyle } from '../../utils/heatmap'

interface HeatmapLayerProps {
  heatmap: Heatmap
  metric: HeatmapMetric
  hourIndex: number
}

/**
 * Draws the corridor grid as canvas rectangles inside a blurred pane, which reads as a smooth heatmap.
 * Rectangles are created once per heatmap; moving the slider only restyles them, so scrubbing
 * through 48 hours never re-renders React components or rebuilds map layers.
 */
export function HeatmapLayer({ heatmap, metric, hourIndex }: HeatmapLayerProps) {
  const map = useMap()
  const renderer = useHeatmapRenderer(map)
  const rectanglesRef = useRef<L.Rectangle[]>([])

  useEffect(() => {
    const halfLat = heatmap.cellSize.lat / 2
    const halfLon = heatmap.cellSize.lon / 2
    const rectangles = heatmap.cells.map((cell) =>
      L.rectangle(
        [
          [cell.lat - halfLat, cell.lon - halfLon],
          [cell.lat + halfLat, cell.lon + halfLon],
        ],
        { renderer, stroke: false, interactive: false, fillOpacity: 0 },
      ),
    )
    const group = L.layerGroup(rectangles).addTo(map)
    rectanglesRef.current = rectangles
    return () => {
      group.remove()
      rectanglesRef.current = []
    }
  }, [map, renderer, heatmap])

  useEffect(() => {
    rectanglesRef.current.forEach((rectangle, index) => {
      const style = cellStyle(metric, heatmap.cells[index][metric][hourIndex])
      rectangle.setStyle(style ? { fillColor: style.color, fillOpacity: style.opacity } : { fillOpacity: 0 })
    })
  }, [heatmap, metric, hourIndex])

  return null
}
