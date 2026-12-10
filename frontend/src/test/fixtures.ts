import type { Checkpoint, RiskLevel, RouteOption, TripPlan } from '../types/trip'

const NO_MILES: Record<RiskLevel, number> = { low: 0, moderate: 0, high: 0, severe: 0, no_travel: 0 }

export function makeCheckpoint(overrides: Partial<Checkpoint> = {}): Checkpoint {
  return {
    mile: 0,
    lat: 41.88,
    lon: -87.63,
    eta: '2026-12-10T15:00:00Z',
    weather: { windMph: 12, rainInPerHr: 0, snowInPerHr: 0 },
    riskLevel: 'low',
    riskReasons: [],
    ...overrides,
  }
}

export function makeRoute(overrides: Partial<RouteOption> = {}): RouteOption {
  return {
    id: 'route-1',
    label: 'Route A',
    rank: 1,
    isRecommended: true,
    distanceMiles: 1002.4,
    durationSeconds: 63_960,
    departureTime: '2026-12-10T15:00:00Z',
    arrivalTime: '2026-12-11T08:46:00Z',
    riskSummary: {
      maxLevel: 'high',
      averageRisk: 0.42,
      milesByLevel: { ...NO_MILES, low: 900, high: 102.4 },
      unknownMiles: 0,
    },
    checkpoints: [makeCheckpoint(), makeCheckpoint({ mile: 25, riskLevel: 'high', riskReasons: ['Wind 38 mph'] })],
    segments: [
      {
        startMile: 0,
        endMile: 25,
        riskLevel: 'high',
        coordinates: [
          [41.88, -87.63],
          [41.9, -88.0],
        ],
      },
    ],
    ...overrides,
  }
}

export function makePlan(overrides: Partial<TripPlan> = {}): TripPlan {
  return {
    origin: { label: 'Chicago, Illinois', lat: 41.88, lon: -87.63 },
    destination: { label: 'Denver, Colorado', lat: 39.74, lon: -104.99 },
    departureTime: '2026-12-10T15:00:00Z',
    loadWeightLbs: 40_000,
    sampleIntervalMiles: 25,
    recommendedRouteId: 'route-1',
    recommendationReason: 'Route A has the fewest Severe miles: 0.0 mi vs 12.0 mi on Route B.',
    advisory: null,
    routes: [makeRoute()],
    heatmap: { startTime: '2026-12-10T15:00:00Z', hours: 48, cellSize: { lat: 0.5, lon: 0.6 }, cells: [] },
    ...overrides,
  }
}
