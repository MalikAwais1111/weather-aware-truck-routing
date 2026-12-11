import L from 'leaflet'
import { useMemo } from 'react'

import { HEATMAP_PANE } from '../constants/map'

export function useHeatmapRenderer(map: L.Map): L.Canvas {
  return useMemo(() => {
    if (!map.getPane(HEATMAP_PANE)) {
      const pane = map.createPane(HEATMAP_PANE)
      pane.classList.add('heatmap-pane')
      pane.style.zIndex = '350'
    }
    return L.canvas({ pane: HEATMAP_PANE, padding: 0.5 })
  }, [map])
}
