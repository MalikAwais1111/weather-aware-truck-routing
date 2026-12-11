import type { LatLngTuple } from 'leaflet'

export const DEFAULT_MAP_CENTER: LatLngTuple = [39.5, -98.35]

export const DEFAULT_MAP_ZOOM = 4

export const BASEMAP_URL = import.meta.env.VITE_BASEMAP_URL ?? 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'

export const BASEMAP_ATTRIBUTION =
  import.meta.env.VITE_BASEMAP_ATTRIBUTION ??
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'

export const HEATMAP_PANE = 'heatmap'
