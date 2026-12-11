# Deployment

The repository includes a [Render](https://render.com) blueprint (`render.yaml`) that creates both services from the
repo. Any host that can run a Python WSGI app and serve static files will also work. The notes at the end cover the
general case.

## Render (recommended)

1. Push the repository to GitHub.
2. In Render, choose **New → Blueprint** and select the repository. Render reads `render.yaml` and proposes two
   services:
   - `truck-routing-api`: Django served by Gunicorn
   - `truck-routing-web`: the built React app as a static site
3. Render asks for the two values marked `sync: false`:
   - On **truck-routing-api**, set `CORS_ALLOWED_ORIGINS` to the static site's URL, for example
     `https://truck-routing-web.onrender.com`
   - On **truck-routing-web**, set `VITE_API_BASE_URL` to the API URL plus `/api`, for example
     `https://truck-routing-api.onrender.com/api`
4. Deploy. When the API is live, `https://<api-host>/api/health/` returns `{"status": "ok"}`.

`VITE_API_BASE_URL` is read at **build** time. If you change it, trigger a new deploy of the static site.

Free Render instances sleep when idle, so the first request after a while can take 30–60 seconds while the API
wakes up.

## Environment variables

### Backend

| Variable               | Default                           | Purpose                                                        |
| ---------------------- | --------------------------------- | -------------------------------------------------------------- |
| `DJANGO_SECRET_KEY`    | insecure dev key                  | **Set in production.**                                         |
| `DJANGO_DEBUG`         | `false`                           | `true` only for local development                              |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1`             | Comma-separated host names; `.onrender.com` matches subdomains |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173`           | Comma-separated frontend origins                               |
| `OSRM_BASE_URL`        | `https://router.project-osrm.org` | Point at your own OSRM server if you run one                   |
| `PHOTON_BASE_URL`      | `https://photon.komoot.io`        | Geocoder                                                       |
| `HTTP_TIMEOUT_SECONDS` | `10`                              | Timeout for each upstream request                              |
| `ROUTE_CACHE_SECONDS`  | `900`                             | How long routes are kept between the two planning calls        |
| `TRIP_PLAN_RATE_LIMIT` | `20/min`                          | Per-client limit for each of the two trip planning endpoints   |
| `PLACES_RATE_LIMIT`    | `60/min`                          | Per-client limit for place search                              |
| `LOG_LEVEL`            | `INFO`                            | Root log level                                                 |

### Frontend

| Variable                   | Default                      | Purpose                                         |
| -------------------------- | ---------------------------- | ----------------------------------------------- |
| `VITE_API_BASE_URL`        | `/api`                       | Where the API lives, including the `/api` path  |
| `VITE_OPEN_METEO_BASE_URL` | `https://api.open-meteo.com` | Weather API the browser calls for the forecasts |
| `VITE_BASEMAP_URL`         | OpenStreetMap standard tiles | Map tile URL template, e.g. a keyed provider    |
| `VITE_BASEMAP_ATTRIBUTION` | OpenStreetMap credit         | Attribution to show with a custom tile provider |

`VITE_*` values are compiled into the JavaScript at build time. After changing one on the host, rebuild and redeploy
the frontend; restarting it is not enough. Only `VITE_API_BASE_URL` has to be set in production. The others have
working defaults.
The backend never calls the weather API, so it needs no weather settings. Free hosts share outgoing IP addresses
between many apps, and Open-Meteo's per-IP free quota runs out quickly there. Fetching from each visitor's browser
avoids that. See [ARCHITECTURE.md](ARCHITECTURE.md#why-the-browser-fetches-the-weather).

## Other hosts

- **Backend:** `pip install -r requirements.txt`, then
  `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60`.
  There is no database and there are no migrations or static files to collect. The trip planner waits on network calls
  most of the time, so threads are a cheap way to serve concurrent users.
- **Frontend:** `npm ci && npm run build`, then serve `frontend/dist/` from any static host (Netlify, Vercel,
  S3 + CloudFront, Nginx). It is a single page with no client-side routes, so no rewrite rules are needed.
- **Several API instances:** the cache and rate-limit counters are in memory per process. Point Django's `CACHES`
  setting at Redis so all instances share forecasts and limits.
