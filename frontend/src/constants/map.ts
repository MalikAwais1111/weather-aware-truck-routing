import type { LatLngTuple } from 'leaflet'

export const DEFAULT_MAP_CENTER: LatLngTuple = [39.5, -98.35]

export const DEFAULT_MAP_ZOOM = 4

export const BASEMAP_URL = 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png'

export const BASEMAP_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'

export const HEATMAP_PANE = 'heatmap'
