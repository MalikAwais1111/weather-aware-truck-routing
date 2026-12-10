# API reference

Base URL: `/api` (proxied by Vite in development; set `VITE_API_BASE_URL` for production builds).

All responses are JSON. Times are ISO 8601 in UTC with a `Z` suffix. Distances are in miles, wind in mph, and rain
and snow in inches per hour.

## `GET /api/health/`

Liveness check, used by the hosting health check.

```json
{ "status": "ok" }
```

## `GET /api/places/?q=<text>`

Place search for the origin and destination inputs. `q` must be 3–200 characters.

```json
{
  "results": [
    {
      "label": "Denver, Colorado, United States",
      "lat": 39.7392364,
      "lon": -104.984862
    },
    {
      "label": "Denver, Iowa, United States",
      "lat": 42.6713752,
      "lon": -92.3372158
    }
  ]
}
```

Rate limit: 60 requests per minute per client.

## `POST /api/trips/plan/`

Plans a trip and returns everything the UI needs. Rate limit: 20 requests per minute per client.

### Request

```json
{
  "origin": {
    "label": "Chicago, Illinois, United States",
    "lat": 41.8781,
    "lon": -87.6298
  },
  "destination": {
    "label": "Denver, Colorado, United States",
    "lat": 39.7392,
    "lon": -104.9903
  },
  "departure_time": "2026-12-10T17:00:00Z",
  "load_weight_lbs": 42000,
  "sample_interval_miles": 25
}
```

| Field                   | Rules                                                               |
| ----------------------- | ------------------------------------------------------------------- |
| `origin`, `destination` | `label` (text), `lat` −90…90, `lon` −180…180; at least 1 mile apart |
| `departure_time`        | ISO 8601; from one hour ago up to 7 days ahead                      |
| `load_weight_lbs`       | 0 – 200,000                                                         |
| `sample_interval_miles` | `10`, `25` or `50` (default `25`)                                   |

### Response (abridged)

Arrays are shortened here. In a real response every heatmap array has 49 entries, one per hour from `start_time`.

```json
{
  "origin": {
    "label": "Chicago, Illinois, United States",
    "lat": 41.8781,
    "lon": -87.6298
  },
  "destination": {
    "label": "Denver, Colorado, United States",
    "lat": 39.7392,
    "lon": -104.9903
  },
  "departure_time": "2026-12-10T17:00:00Z",
  "load_weight_lbs": 42000.0,
  "sample_interval_miles": 25,
  "recommended_route_id": "route-2",
  "recommendation_reason": "Route B has the fewest Severe miles: 0.0 mi vs 37.5 mi on Route A.",
  "advisory": null,
  "routes": [
    {
      "id": "route-1",
      "label": "Route A",
      "rank": 2,
      "is_recommended": false,
      "distance_miles": 1003.1,
      "duration_seconds": 63960,
      "departure_time": "2026-12-10T17:00:00Z",
      "arrival_time": "2026-12-11T10:46:00Z",
      "risk_summary": {
        "max_level": "severe",
        "average_risk": 0.31,
        "miles_by_level": {
          "low": 840.6,
          "moderate": 75.0,
          "high": 50.0,
          "severe": 37.5,
          "no_travel": 0.0
        },
        "unknown_miles": 0.0
      },
      "checkpoints": [
        {
          "mile": 75.0,
          "lat": 41.90549,
          "lon": -88.99187,
          "eta": "2026-12-10T18:06:37Z",
          "weather": {
            "wind_mph": 38.4,
            "rain_in_per_hr": 0.02,
            "snow_in_per_hr": 0.0
          },
          "risk_level": "severe",
          "risk_score": 3,
          "risk_reasons": ["Wind 38 mph with a 42,000 lb load"]
        }
      ],
      "segments": [
        {
          "start_mile": 50.0,
          "end_mile": 75.0,
          "risk_level": "severe",
          "coordinates": [
            [41.88, -88.62],
            [41.89, -88.81],
            [41.90549, -88.99187]
          ]
        }
      ]
    }
  ],
  "heatmap": {
    "start_time": "2026-12-10T17:00:00Z",
    "hours": 48,
    "cell_size": { "lat": 0.56442, "lon": 0.74964 },
    "cells": [
      {
        "lat": 41.62,
        "lon": -88.31,
        "risk": [0, 0, 1, 2],
        "wind_mph": [12.1, 14.0, 26.3, 36.2],
        "rain_in_per_hr": [0.0, 0.0, 0.01, 0.0],
        "snow_in_per_hr": [0.0, 0.0, 0.0, 0.0]
      }
    ]
  }
}
```

Field notes:

- `routes` are in the order the router returned them (Route A is usually the fastest). Use `rank` (1 = best) for
  ordering by safety.
- `risk_level` is one of `low`, `moderate`, `high`, `severe`, `no_travel`, or `null` when no forecast was available.
  `risk_score` is the same as a number, 0–4.
- `segments` cover the route from start to end, one per pair of consecutive checkpoints. Joining their coordinates
  gives the full route line.
- Heatmap arrays have `hours + 1` entries. Entries can be `null` where the forecast has no value.
- `advisory` is a warning to show prominently, or `null`.

### Errors

| Status | When                                          | Body example                                                                       |
| ------ | --------------------------------------------- | ---------------------------------------------------------------------------------- |
| 400    | Validation failed                             | `{"departure_time": ["Departure time cannot be in the past."]}`                    |
| 422    | No drivable route between the points          | `{"detail": "No drivable route connects these locations."}`                        |
| 429    | Rate limit exceeded                           | `{"detail": "Request was throttled. Expected available in 12 seconds."}`           |
| 502    | Routing, weather or geocoding provider failed | `{"detail": "Weather service is unavailable: the request could not be completed"}` |
