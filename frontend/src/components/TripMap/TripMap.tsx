import L from 'leaflet'
import { useEffect } from 'react'
import { CircleMarker, MapContainer, TileLayer, Tooltip, useMap } from 'react-leaflet'

import { BASEMAP_ATTRIBUTION, BASEMAP_URL, DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM } from '../../constants/map'
import type { HeatmapMetric, TripPlan } from '../../types/trip'
import { CheckpointMarkers } from '../CheckpointMarkers'
import { HeatmapLayer } from '../HeatmapLayer'
import { RouteLayer } from '../RouteLayer'
import styles from './TripMap.module.css'

interface TripMapProps {
  plan: TripPlan | null
  selectedRouteId: string | null
  onSelectRoute: (routeId: string) => void
  heatmapMetric: HeatmapMetric
  heatmapHour: number
  showHeatmap: boolean
}

export function TripMap({
  plan,
  selectedRouteId,
  onSelectRoute,
  heatmapMetric,
  heatmapHour,
  showHeatmap,
}: TripMapProps) {
  const selectedRoute = plan?.routes.find((route) => route.id === selectedRouteId)
  const otherRoutes = plan?.routes.filter((route) => route.id !== selectedRouteId) ?? []

  return (
    <MapContainer className={styles.map} center={DEFAULT_MAP_CENTER} zoom={DEFAULT_MAP_ZOOM} preferCanvas>
      <TileLayer url={BASEMAP_URL} attribution={BASEMAP_ATTRIBUTION} className="basemap-tiles" maxZoom={19} />
      {plan && (
        <>
          <FitToPlan plan={plan} />
          {showHeatmap && <HeatmapLayer heatmap={plan.heatmap} metric={heatmapMetric} hourIndex={heatmapHour} />}
          {otherRoutes.map((route) => (
            <RouteLayer key={route.id} route={route} isSelected={false} onSelect={onSelectRoute} />
          ))}
          {selectedRoute && (
            <>
              <RouteLayer route={selectedRoute} isSelected onSelect={onSelectRoute} />
              <CheckpointMarkers checkpoints={selectedRoute.checkpoints} />
            </>
          )}
          <EndpointMarker position={[plan.origin.lat, plan.origin.lon]} label={`Origin: ${plan.origin.label}`} />
          <EndpointMarker
            position={[plan.destination.lat, plan.destination.lon]}
            label={`Destination: ${plan.destination.label}`}
          />
        </>
      )}
    </MapContainer>
  )
}

function FitToPlan({ plan }: { plan: TripPlan }) {
  const map = useMap()

  useEffect(() => {
    const points = plan.routes.flatMap((route) => route.segments.flatMap((segment) => segment.coordinates))
    if (points.length > 0) map.fitBounds(L.latLngBounds(points), { padding: [48, 48] })
  }, [map, plan])

  return null
}

function EndpointMarker({ position, label }: { position: [number, number]; label: string }) {
  return (
    <CircleMarker
      center={position}
      radius={9}
      pathOptions={{ color: '#ffffff', weight: 3, fillColor: '#0b3d4a', fillOpacity: 1 }}
    >
      <Tooltip direction="top" offset={[0, -8]}>
        {label}
      </Tooltip>
    </CircleMarker>
  )
}
