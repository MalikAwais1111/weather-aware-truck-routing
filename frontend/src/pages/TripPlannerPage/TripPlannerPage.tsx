import { useState } from 'react'

import { CheckpointTimeline } from '../../components/CheckpointTimeline'
import { HeatmapControls } from '../../components/HeatmapControls'
import { MapLegend } from '../../components/MapLegend'
import { RecommendationBanner } from '../../components/RecommendationBanner'
import { RouteList } from '../../components/RouteList'
import { StatusMessage } from '../../components/StatusMessage'
import { TripForm } from '../../components/TripForm'
import { TripMap } from '../../components/TripMap'
import { useTripPlan } from '../../hooks/useTripPlan'
import type { HeatmapMetric, TripPlan, TripPlanRequest, TripPlanStage } from '../../types/trip'
import styles from './TripPlannerPage.module.css'

const STAGE_MESSAGES: Record<TripPlanStage, string> = {
  routes: 'Finding three route options and their checkpoints...',
  weather: 'Downloading the hourly forecast along each route...',
  scoring: 'Scoring weather risk and picking the safest route...',
}

export function TripPlannerPage() {
  const tripPlan = useTripPlan()
  const [selectedRouteId, setSelectedRouteId] = useState<string | null>(null)
  const [heatmapHour, setHeatmapHour] = useState(0)
  const [heatmapMetric, setHeatmapMetric] = useState<HeatmapMetric>('risk')
  const [showHeatmap, setShowHeatmap] = useState(true)

  const plan = tripPlan.data ?? null
  const selectedRoute = plan?.routes.find((route) => route.id === selectedRouteId) ?? null

  const handleSubmit = (request: TripPlanRequest) => {
    tripPlan.mutate(request, {
      onSuccess: (result: TripPlan) => {
        setSelectedRouteId(result.recommendedRouteId)
        setHeatmapHour(0)
      },
    })
  }

  return (
    <div className={styles.layout}>
      <aside className={styles.sidebar}>
        <header className={styles.header}>
          <h1 className={styles.title}>Weather-Aware Truck Routing</h1>
          <p className={styles.subtitle}>Compare routes by weather risk, load and drive time.</p>
        </header>

        <TripForm onSubmit={handleSubmit} isSubmitting={tripPlan.isPending} />

        <div className={styles.results} aria-live="polite">
          {tripPlan.isError && <StatusMessage tone="error">{tripPlan.error.message}</StatusMessage>}
          {tripPlan.isPending && <StatusMessage>{STAGE_MESSAGES[tripPlan.stage ?? 'routes']}</StatusMessage>}
          {!plan && !tripPlan.isPending && !tripPlan.isError && (
            <StatusMessage>
              Choose an origin and destination, then we will compare three routes and recommend the safest one.
            </StatusMessage>
          )}
          {plan && !tripPlan.isPending && (
            <>
              <RecommendationBanner plan={plan} />
              <RouteList routes={plan.routes} selectedRouteId={selectedRouteId} onSelect={setSelectedRouteId} />
              {selectedRoute && (
                <CheckpointTimeline routeLabel={selectedRoute.label} checkpoints={selectedRoute.checkpoints} />
              )}
            </>
          )}
        </div>
      </aside>

      <main className={styles.mapArea}>
        <TripMap
          plan={plan}
          selectedRouteId={selectedRouteId}
          onSelectRoute={setSelectedRouteId}
          heatmapMetric={heatmapMetric}
          heatmapHour={heatmapHour}
          showHeatmap={showHeatmap}
        />
        <div className={styles.legend}>
          <MapLegend metric={heatmapMetric} showHeatmap={Boolean(plan) && showHeatmap} />
        </div>
        {plan && (
          <div className={styles.controls}>
            <HeatmapControls
              startTime={plan.heatmap.startTime}
              hours={plan.heatmap.hours}
              hourIndex={heatmapHour}
              onHourChange={setHeatmapHour}
              metric={heatmapMetric}
              onMetricChange={setHeatmapMetric}
              visible={showHeatmap}
              onVisibleChange={setShowHeatmap}
            />
          </div>
        )}
      </main>
    </div>
  )
}
