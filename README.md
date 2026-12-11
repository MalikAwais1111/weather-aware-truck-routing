# Weather-Aware Truck Routing

A React + Django web app that helps a truck driver pick the safest route between two places. It compares three
route options, checks the forecast at regular checkpoints along each one _for the time the truck will actually be
there_, scores the risk using the wind / rain / snow and load-weight rules from the brief, and recommends a route.

Everything is shown on one map: the three routes, risk-coloured checkpoints with ETAs, route summaries, and a
weather heatmap of the trip corridor that you can scrub from departure to 48 hours later.

## Contents

- [What it does](#what-it-does)
- [Tech stack](#tech-stack)
- [Running it locally](#running-it-locally)
- [Project structure](#project-structure)
- [How it works, briefly](#how-it-works-briefly)
- [Testing and code quality](#testing-and-code-quality)
- [Known limitations](#known-limitations)
- Deeper docs: [Architecture](docs/ARCHITECTURE.md) · [Risk model and recommendation](docs/RISK_MODEL.md) ·
  [API reference](docs/API.md) · [Deployment](docs/DEPLOYMENT.md)

## What it does

**The driver enters**

- Origin and destination (autocomplete search)
- Departure date and time
- Load weight in pounds
- How often to check the weather: every 10, 25 or 50 miles

**The app then**

1. Gets three route options from a routing API.
2. Places a checkpoint every 10 / 25 / 50 miles on each route and works out when the truck reaches it, using the
   router's per-segment travel times rather than an average speed.
3. Looks up the hourly forecast for each checkpoint at that ETA (wind, rain, snow).
4. Classifies every checkpoint as Low, Moderate, High, Severe or No Travel, applying the load rules
   (for example, 45–54 mph wind with more than 30,000 lb becomes No Travel).
5. Totals the miles at each risk level per route and recommends one, preferring in order: fewest Severe miles,
   fewest High miles, lowest average risk, shortest travel time. It also says _why_ in plain words.
6. Draws it all on the map, with a heatmap of the corridor and a 0–48 hour forecast slider.

## Tech stack

| Layer    | Choice                                                    | Why                                                                                  |
| -------- | --------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Backend  | Django 5, Django REST Framework                           | Required by the brief; DRF gives validation and consistent error responses.          |
| Routing  | [OSRM](https://project-osrm.org/) public server           | Free, no key, returns full geometry with per-segment durations.                      |
| Weather  | [Open-Meteo](https://open-meteo.com/) forecast API        | Free, no key, hourly forecasts for many points in a single request, in mph / inches. |
| Geocode  | [Photon](https://photon.komoot.io/) (OpenStreetMap data)  | Free, built for type-ahead search.                                                   |
| Frontend | React 19, TypeScript, Vite                                | Required by the brief; TypeScript keeps the API contract honest.                     |
| Data     | TanStack Query                                            | Caching, cancellation and loading states for API calls without hand-rolled effects.  |
| Map      | Leaflet + react-leaflet, CARTO light basemap              | Lightweight, canvas rendering for routes and the heatmap.                            |
| Tests    | pytest + pytest-django + responses; Vitest + Testing Lib. | Fast unit tests on both sides, no network needed.                                    |

No API keys are needed to run the project.

## Running it locally

You need **Python 3.12+** and **Node 20+**.

### 1. Backend (http://localhost:8000)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
python manage.py runserver
```

Check it is up: `curl http://localhost:8000/api/health/` should return `{"status": "ok"}`.

### 2. Frontend (http://localhost:5173)

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server proxies `/api` to `localhost:8000`, so there is nothing else to configure. Open
http://localhost:5173, pick an origin and destination, and press **Find safest route**.

### Useful commands

| Where      | Command                                 | What it does                        |
| ---------- | --------------------------------------- | ----------------------------------- |
| `backend`  | `pytest`                                | Run the backend test suite          |
| `backend`  | `ruff check . && ruff format --check .` | Lint and format check               |
| `frontend` | `npm test`                              | Run the frontend test suite         |
| `frontend` | `npm run test:coverage`                 | Tests with a coverage report        |
| `frontend` | `npm run lint`                          | Lint with oxlint                    |
| `frontend` | `npm run format`                        | Format with Prettier                |
| `frontend` | `npm run build`                         | Type-check and build for production |

## Project structure

```
weather-aware-truck-routing/
├── backend/
│   ├── config/                 Django settings, root URLs, WSGI
│   └── trips/
│       ├── api/                HTTP layer: views, request serializers, response presenters, error mapping
│       ├── services/           Orchestration: route options, weather lookups with caching, the trip planner
│       ├── clients/            Thin clients for OSRM, Open-Meteo and Photon
│       ├── domain/             Pure logic, no Django: geometry, sampling, risk rules, ranking, corridor grid
│       └── tests/              One test module per unit, plus API tests
├── frontend/
│   └── src/
│       ├── api/                HTTP client, DTO types, snake_case → camelCase mappers, endpoint functions
│       ├── hooks/              React Query hooks and small reusable hooks (debounce, heatmap renderer)
│       ├── components/         One folder per component: .tsx, .module.css, test, index.ts
│       ├── pages/              Page-level composition and state (TripPlannerPage)
│       ├── types/              Shared domain types
│       ├── utils/              Formatting, risk colours, heatmap colour scales, date helpers
│       ├── constants/          App and map configuration
│       ├── styles/             Global CSS variables and resets
│       └── test/               Test setup and fixtures
├── docs/                       Architecture, risk model, API and deployment notes
├── render.yaml                 One-click Render deployment for both services
└── .github/workflows/ci.yml    Lint, test and build on every push
```

Components never call `fetch` themselves. They get data through hooks in `hooks/`, which call functions in `api/`.

## How it works, briefly

A single request, `POST /api/trips/plan/`, does the heavy lifting on the server:

```
routes (OSRM) ──► checkpoints + ETAs ──► forecasts (Open-Meteo, batched + cached) ──► risk per checkpoint
                                                                                            │
heatmap grid over the corridor ◄─────────── same forecast request ◄─────────────────────────┤
                                                                                            ▼
                                                     miles per risk level ──► ranking ──► recommendation
```

- **Three routes.** OSRM's public server often returns only one or two alternatives. When it does, we ask for routes
  forced through a point offset to either side of the trip's midpoint and keep the ones that are genuinely different
  (less than 80% overlap) and not much slower (under 1.6× the fastest).
- **ETAs.** Travel time to each checkpoint comes from OSRM's per-segment durations, so slow city stretches push later
  checkpoints back realistically.
- **Weather at the right time.** Wind uses the nearest forecast hour. Rain and snow are hourly totals, so we use the
  hour the truck is actually in.
- **Miles at each level.** A stretch between two checkpoints takes the worse of its two ends. For a safety decision we
  would rather over-count bad miles than miss them.
- **Heatmap.** The server builds a grid over the corridor around all three routes (capped at about 260 cells) and
  returns 49 hourly values per cell in the same response. The browser never goes back to the server while you move the
  slider. It just recolours canvas rectangles in a blurred map pane, which is why scrubbing is smooth.

The full reasoning, including threshold boundaries, is in [docs/RISK_MODEL.md](docs/RISK_MODEL.md).

## Testing and code quality

- **Backend:** 94 tests covering every risk threshold boundary and load rule, checkpoint spacing and ETA maths,
  forecast-hour lookup, the ranking order, route option selection, weather batching and caching, the external API
  clients (mocked with `responses`) and the HTTP endpoints. They run in under a second and never touch the network.
- **Frontend:** 42 tests covering the API layer and mappers, formatting and colour utilities, the debounce hook, and
  the form, autocomplete, route cards, recommendation banner and heatmap controls.
- **Tooling:** Ruff (lint and format) for Python, oxlint and Prettier for TypeScript, strict TypeScript, and a GitHub
  Actions workflow that runs all of it plus a production build.

## Known limitations

- **Car routing, not truck routing.** The public OSRM server only has a car profile, so it does not know about truck
  restrictions (low bridges, weight limits) and its travel times are a little optimistic for a loaded truck. Swapping in
  a truck-aware router such as OpenRouteService's `driving-hgv` profile only means writing a new client in
  `backend/trips/clients/`.
- **Free public APIs.** OSRM's demo server and Open-Meteo's free tier are rate-limited and have no uptime guarantee.
  Weather lookups are de-duplicated on a ~3 mile grid and cached for 15 minutes to stay well inside the limits, and an
  `OPEN_METEO_API_KEY` setting is there for the commercial endpoint.
- **Forecast range.** Departures are limited to the next 7 days so even a long trip stays inside the forecast window.
  If any part of a trip still falls outside it, those miles are reported as "unknown" rather than guessed.
- **Sustained wind, not gusts.** The thresholds are applied to the 10 m sustained wind speed, which is how the rules
  read. Gusts would be easy to add if the business wants a stricter reading.
- **In-memory cache.** The cache and rate limiting are per process. With several server instances you would point
  Django's cache at Redis. That is a settings change, not a code change.
