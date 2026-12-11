# Architecture

## Overview

```mermaid
flowchart LR
    subgraph Browser
        UI[React components] --> Hooks[hooks/ - React Query]
        Hooks --> Services[services/ - trip planning steps]
        Services --> API[api/ - typed client + mappers]
    end

    API -- "GET /api/places/" --> Views
    API -- "POST /api/trips/forecast-points/" --> Views
    API -- "POST /api/trips/plan/" --> Views
    API -- "GET /v1/forecast" --> Meteo[(Open-Meteo)]

    subgraph Django
        Views[trips/api - views, serializers, presenters] --> Planner[services/trip_planner]
        Planner --> Options[services/route_options]
        Planner --> Domain[domain/ - pure logic]
        Options --> OSRMClient[clients/osrm]
        Views --> PhotonClient[clients/photon]
    end

    OSRMClient --> OSRM[(OSRM)]
    PhotonClient --> Photon[(Photon)]
```

Place search runs while the user types. Submitting the form runs three steps:

1. **Lay out the trip.** `POST /api/trips/forecast-points/` finds three routes, places the checkpoints, builds the
   heatmap grid, and returns the forecast points and hours that all of that needs.
2. **Download the weather.** The browser calls Open-Meteo directly for those points.
3. **Score the trip.** `POST /api/trips/plan/` receives the forecasts and does everything else: weather at each ETA,
   risk levels, load rules, stretch miles, ranking, the recommendation and the heatmap.

The plan response holds everything the UI needs, so after that the map, route switching and the forecast slider run
entirely in the browser.

### Why the browser fetches the weather

Open-Meteo's free tier limits calls per IP address, and every location in a multi-location request counts as one
call. A plan needs a few hundred locations. On a free host the backend shares its outgoing IP with many other apps,
and the weather API answered most of its requests with HTTP 429. Each visitor's browser has its own quota, so moving
that one download to the browser fixes the problem for good without a paid key. The split also keeps every rule on
the server: the browser only moves numbers from Open-Meteo to Django and never decides anything.

Between the two backend calls the routes are kept in Django's cache for 15 minutes, keyed by origin and destination,
so OSRM is asked once per trip. If the cache misses, for example because the second call lands on another worker
process, the routes are fetched again. OSRM returns the same routes for the same input, so the forecast points still
match.

## Backend

The `trips` app is split into layers. Each layer only depends on the ones below it.

| Layer    | Folder            | Responsibility                                                        | Knows about Django? |
| -------- | ----------------- | --------------------------------------------------------------------- | ------------------- |
| HTTP     | `trips/api/`      | Parse and validate requests, call a service, shape the JSON response  | Yes                 |
| Services | `trips/services/` | Orchestrate a use case: which clients to call, in what order, caching | Settings and cache  |
| Clients  | `trips/clients/`  | Talk to one external API each and turn its JSON into domain objects   | Settings only       |
| Domain   | `trips/domain/`   | Geometry, sampling, risk rules, ranking, corridor grid                | No                  |

Some reasons behind that split:

- **The rules are the product.** Risk thresholds and ranking are what a reviewer, or a future teammate, will most
  want to check. Keeping them in plain Python with frozen dataclasses means you can read `domain/risk.py` without
  knowing anything about Django or HTTP, and test it with plain values.
- **External APIs are swappable.** Each client returns domain objects (`RoutePath`, `Place`), and forecasts arrive
  as `HourlyForecast` objects whatever their source. Moving to a truck-aware router means writing one new client.
  Nothing else changes.
- **Services are easy to fake.** `TripPlanner` receives its router in its constructor and the forecasts as an
  argument. The tests pass small fakes, for example "stormy north of latitude 39.75", and check the end-to-end
  behaviour without any network.
- **Presenters own the JSON shape.** `api/presenters.py` is the only place that knows the response format, including
  rounding. The domain keeps full precision.

### Request lifecycle

`POST /api/trips/forecast-points/`:

1. `TripRequestSerializer` validates the input: coordinates in range, a departure no earlier than one hour ago and
   at most seven days ahead, a load between 0 and 200,000 lb, an interval of 10, 25 or 50, and an origin different
   from the destination.
2. `TripPlanner.forecast_request()` lays out the trip:
   1. `find_route_options` gets up to three distinct routes (see the README for the detour strategy).
   2. `checkpoint_positions` places checkpoints and works out their travel-time offsets.
   3. `build_corridor_grid` builds the heatmap grid around all routes.
   4. Every checkpoint and grid cell is snapped to a 0.05° lattice and de-duplicated, and the forecast window is
      worked out from the departure and the longest drive.
3. `present_forecast_request` returns the window and the points.

`POST /api/trips/plan/`:

1. `TripPlanRequestSerializer` validates the same trip fields plus the forecasts. It checks the shape of every
   series in one pass rather than with a field object per number, which keeps big trips fast.
2. `TripPlanner.plan()` lays out the trip again, from the cached routes. It looks up each checkpoint's forecast in a
   `ForecastLookup`, assesses it at its ETA, computes stretches and summaries, ranks the routes and builds the
   heatmap. A point with no forecast becomes an unknown risk instead of an error.
3. `present_trip_plan` turns the result into JSON.

Errors from external services become `ExternalServiceError` (HTTP 502). "No road connects these points" becomes
`RouteNotFoundError` (HTTP 422). Validation errors use DRF's standard 400 format. The custom exception handler in
`api/exception_handler.py` does this mapping. Upstream failures are logged on the server, and the user only sees a
short, safe message.

### Performance notes

- A Chicago → Denver plan (three routes of about 1,000 miles, 25-mile checkpoints) takes a few seconds end to end.
  Most of that is the routing API and the weather download.
- Weather points are snapped to a 0.05° lattice and de-duplicated across routes and heatmap cells. Chicago → Denver
  needs about 400 points; coast to coast at 10-mile checkpoints roughly 1,100. The browser requests them 50 locations
  at a time, four requests at once, and retries a request that fails on the network or with a 5xx.
- The browser keeps downloaded forecasts for 15 minutes. Planning the same trip again with another load weight or
  checkpoint interval only downloads the points it has not seen, which saves the visitor's weather quota.
- Route geometry is thinned to one point every 0.25 miles before it is sent to the browser. Responses are gzip
  compressed by Django's `GZipMiddleware`.
- Throttling (`ScopedRateThrottle`) limits trip plans to 20 per minute and place searches to 60 per minute per client,
  which protects the free upstream APIs.

## Frontend

```
src/
├── api/          fetch wrapper (ApiError), DTO types, mappers, backend and Open-Meteo calls
├── services/     tripPlanning: runs the three planning steps in order
├── hooks/        usePlaceSearch, useTripPlan, useDebouncedValue, useHeatmapRenderer
├── components/   one folder per component (tsx + module.css + test + index.ts)
├── pages/        TripPlannerPage, which composes the components and owns page state
├── types/        camelCase domain types used across the app
├── utils/        formatting, risk colours, heatmap colour scales, date helpers
└── constants/    API base URL, sample intervals, map defaults
```

### Data flow rules

- **Components never fetch.** They receive data as props or through a hook. `usePlaceSearch` wraps TanStack Query
  around a function in `api/`. `useTripPlan` wraps it around `services/tripPlanning.ts`, which chains the three
  planning calls and reports which step is running, so the page can say "Downloading the hourly forecast...".
- **The API layer owns the wire format.** The backend speaks snake_case. `api/dto.ts` describes those payloads
  exactly, and `api/mappers.ts` converts them to the camelCase types in `types/`. If the backend contract changes,
  only those two files change.
- **Page state lives in one place.** `TripPlannerPage` holds the selected route, the heatmap hour, the metric and
  visibility, and passes them down. There is not enough shared state to justify a global store.

### Map and heatmap performance

The brief puts a lot of weight on map and heatmap smoothness, so a few choices are deliberate:

- **Canvas, not SVG.** The map is created with `preferCanvas`, so hundreds of route segments and checkpoint markers
  are drawn to a canvas instead of becoming hundreds of DOM nodes.
- **The heatmap is imperative.** `HeatmapLayer` creates one Leaflet rectangle per grid cell when a new plan arrives.
  Moving the slider only calls `setStyle` on those rectangles. No React components re-render per cell, and no layers
  are rebuilt.
- **The smoothing is CSS.** The rectangles live in their own map pane with a CSS `blur()` filter. The GPU turns the
  grid into a smooth heatmap for free, and it still lines up exactly with the underlying data.
- **All 49 hours ship in the first response.** The slider never waits on the network.
- **Memoised route layers.** `RouteLayer` and `CheckpointMarkers` are wrapped in `React.memo`, and their inputs are
  stable, so moving the slider does not redraw the routes.
- **Debounced autocomplete.** Place search waits 300 ms after typing stops, needs three characters, cancels
  superseded requests, and keeps results cached for five minutes.

### Accessibility

The autocomplete follows the WAI-ARIA combobox pattern (arrow keys, Enter and Escape). Route cards are toggle buttons
with `aria-pressed`. The slider announces both the offset and the clock time. The stacked risk bar has a text
alternative, and errors and advisories use `role="alert"`.
