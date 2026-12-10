# Architecture

## Overview

```mermaid
flowchart LR
    subgraph Browser
        UI[React components] --> Hooks[hooks/ - React Query]
        Hooks --> API[api/ - typed client + mappers]
    end

    API -- "GET /api/places/" --> Views
    API -- "POST /api/trips/plan/" --> Views

    subgraph Django
        Views[trips/api - views, serializers, presenters] --> Planner[services/trip_planner]
        Planner --> Options[services/route_options]
        Planner --> Weather[services/weather_service]
        Planner --> Domain[domain/ - pure logic]
        Options --> OSRMClient[clients/osrm]
        Weather --> MeteoClient[clients/open_meteo]
        Views --> PhotonClient[clients/photon]
    end

    OSRMClient --> OSRM[(OSRM)]
    MeteoClient --> Meteo[(Open-Meteo)]
    PhotonClient --> Photon[(Photon)]
```

The browser makes two kinds of calls: place search while the user types, and one trip plan request when they submit.
The trip plan response holds everything the UI needs (routes, checkpoints, summaries and the full 48-hour heatmap),
so after that the map, route switching and the forecast slider run entirely in the browser.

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
- **External APIs are swappable.** Each client returns domain objects (`RoutePath`, `HourlyForecast`, `Place`).
  Moving to a truck-aware router or a paid weather provider means writing one new client. Nothing else changes.
- **Services are easy to fake.** `TripPlanner` receives its router and weather service in its constructor. The
  tests pass small fakes, for example "stormy north of latitude 39.75", and check the end-to-end behaviour without
  any network.
- **Presenters own the JSON shape.** `api/presenters.py` is the only place that knows the response format, including
  rounding. The domain keeps full precision.

### Request lifecycle: `POST /api/trips/plan/`

1. `TripPlanRequestSerializer` validates the input: coordinates in range, a departure no earlier than one hour ago
   and at most seven days ahead, a load between 0 and 200,000 lb, an interval of 10, 25 or 50, and an origin
   different from the destination.
2. `TripPlanner.plan()`:
   1. `find_route_options` gets up to three distinct routes (see the README for the detour strategy).
   2. `checkpoint_positions` places checkpoints and works out their travel-time offsets.
   3. `build_corridor_grid` builds the heatmap grid around all routes.
   4. `WeatherService.forecasts_for` fetches every checkpoint and grid cell in one de-duplicated, batched, parallel,
      cached call.
   5. Each checkpoint is assessed at its ETA. Stretches and summaries are computed, and routes are ranked.
3. `present_trip_plan` turns the result into JSON.

Errors from external services become `ExternalServiceError` (HTTP 502). "No road connects these points" becomes
`RouteNotFoundError` (HTTP 422). Validation errors use DRF's standard 400 format. The custom exception handler in
`api/exception_handler.py` does this mapping. Upstream failures are logged on the server, and the user only sees a
short, safe message.

### Performance notes

- A Chicago → Denver plan (three routes of about 1,000 miles, 25-mile checkpoints) takes about 3 seconds end to end.
  Most of that is the routing API.
- Weather points are snapped to a 0.05° lattice and de-duplicated across routes and heatmap cells. Coast to coast at
  10-mile checkpoints that comes to roughly 900 lookups in about 18 requests of 50 locations, sent four at a time.
- Route geometry is thinned to one point every 0.25 miles before it is sent to the browser. Responses are gzip
  compressed by Django's `GZipMiddleware`.
- Throttling (`ScopedRateThrottle`) limits trip plans to 20 per minute and place searches to 60 per minute per client,
  which protects the free upstream APIs.

## Frontend

```
src/
├── api/          fetch wrapper (ApiError), DTO types, mappers, endpoint functions
├── hooks/        usePlaceSearch, useTripPlan, useDebouncedValue, useHeatmapRenderer
├── components/   one folder per component (tsx + module.css + test + index.ts)
├── pages/        TripPlannerPage, which composes the components and owns page state
├── types/        camelCase domain types used across the app
├── utils/        formatting, risk colours, heatmap colour scales, date helpers
└── constants/    API base URL, sample intervals, map defaults
```

### Data flow rules

- **Components never fetch.** They receive data as props or through a hook. `usePlaceSearch` and `useTripPlan` wrap
  TanStack Query around functions in `api/`.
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
