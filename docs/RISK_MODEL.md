# Risk model and route recommendation

This document explains exactly how a route goes from "a line on a map" to "Low / Moderate / High / Severe /
No Travel" and how one route gets recommended over the others. The logic lives in `backend/trips/domain/` and has no
Django or network dependencies, so it is easy to read and test in isolation.

## 1. Checkpoints

**File:** `domain/sampling.py`

The driver chooses an interval of 10, 25 or 50 miles. On each route we place a checkpoint at mile 0, then every
interval, then one at the destination. If the last regular checkpoint lands within 5% of an interval from the
destination, we move it onto the destination instead of adding a near-duplicate.

Distances come from the route geometry (haversine between consecutive points), so checkpoint positions match what
is drawn on the map.

### When does the truck get there?

OSRM returns a travel time for every tiny segment of the route. We add those up to get the time at each vertex and
interpolate between vertices for the exact checkpoint position. OSRM's route total also includes turn and traffic
signal penalties that the per-segment values leave out, so we scale the running total to match the route duration.
The ETA at the destination then equals the arrival time shown on the route card.

```
checkpoint ETA = departure time + time to reach that point along the route
```

If segment durations are ever missing, time is spread by distance instead.

## 2. Weather at each checkpoint

**Files:** `frontend/src/api/weatherApi.ts`, `domain/forecast.py`

For each checkpoint the browser fetches Open-Meteo's hourly forecast in mph and inches and sends it to the backend,
which picks the right hour:

| Variable | Open-Meteo field   | Meaning in the API         | Hour we use                    |
| -------- | ------------------ | -------------------------- | ------------------------------ |
| Wind     | `wind_speed_10m`   | Instantaneous, at the hour | The hour nearest the ETA       |
| Rain     | `rain` + `showers` | Total over the past hour   | The hour that contains the ETA |
| Snow     | `snowfall`         | Snow depth over past hour  | The hour that contains the ETA |

Open-Meteo splits rain into large-scale `rain` and convective `showers`. A driver experiences both as rain, so we
add them together.

Many checkpoints are close together, and the three routes share stretches. Before any weather is fetched the backend
snaps each point to a 0.05° lattice (about 3 miles, roughly the resolution of the forecast models), so each unique
point is fetched once. The browser requests them 50 locations at a time, a few requests in parallel, and keeps them
for 15 minutes. If a point's forecast is missing, its checkpoint is marked unknown rather than guessed.

## 3. Classifying a checkpoint

**File:** `domain/risk.py`

### Base thresholds

| Condition    | Low    | Moderate      | High          | Severe      | No Travel |
| ------------ | ------ | ------------- | ------------- | ----------- | --------- |
| Wind (mph)   | < 25   | 25 – < 35     | 35 – < 45     | 45 – < 55   | ≥ 55      |
| Rain (in/hr) | < 0.10 | 0.10 – < 0.25 | 0.25 – < 0.50 | 0.50 – 1.00 | > 1.00    |
| Snow (in/hr) | < 0.5  | 0.5 – < 1.0   | 1.0 – < 2.0   | 2.0 – 3.0   | > 3.0     |

The brief's ranges touch at their edges (for example "0.10–0.25" and "0.25–0.50"), so we had to choose a side.
A value exactly on a boundary goes to the **higher** level: 0.25 in/hr of rain is High. The exceptions are the top
end of rain and snow, where the brief says "> 1.00" and "> 3.0" for No Travel. Exactly 1.00 in/hr of rain is
therefore Severe, not No Travel. Wind is given in whole numbers in the brief; we treat 34.9 mph as Moderate and
35.0 as High.

### Load rules

Strong crosswinds are more dangerous for heavier trucks. After classifying wind on its own:

| Wind level | Load        | Becomes   |
| ---------- | ----------- | --------- |
| ≥ 55 mph   | any         | No Travel |
| 45–54 mph  | > 30,000 lb | No Travel |
| 35–44 mph  | > 40,000 lb | Severe    |

The comparisons are strict, as written: exactly 30,000 lb at 50 mph stays Severe.

### Combining factors

A checkpoint's level is the worst of its wind (after load rules), rain and snow levels. We also record which
factor(s) caused it, for example `"Wind 47 mph with a 42,000 lb load"`, and show that in the UI.

If there is no forecast for a checkpoint (the ETA is outside the forecast window), its level is **unknown**. We never
guess.

## 4. From checkpoints to miles

**File:** `domain/recommendation.py`

Each stretch between two consecutive checkpoints is given the **worse** of the two checkpoint levels. Weather can
change between samples, and for a safety tool over-counting bad miles is better than missing them. If only one end is
known, that level is used. If neither is, the stretch counts as unknown miles.

For every route we then compute:

- miles at each level (Low, Moderate, High, Severe, No Travel) plus unknown miles
- **average risk**: the distance-weighted mean of the levels scored 0 (Low) to 4 (No Travel), over known miles
- **worst level** on the route

The same stretches are drawn on the map, so the colours you see match the totals on the route card.

## 5. Choosing the route

Routes are sorted by this key, compared left to right:

1. **No Travel miles** (fewest first)
2. **Severe miles**
3. **High miles**
4. **Average risk**
5. **Travel time**

Steps 2 to 5 are the brief's order. We added step 1 because a No Travel stretch is worse than any Severe one. Without
it, a route with 1 mile of No Travel could beat a route with 2 miles of Severe, which is clearly wrong. Mileages are
compared to 0.1 mile and average risk to two decimals, so tiny floating-point differences never decide the outcome.

### Explaining the choice

The recommendation comes with a one-line reason. We compare the winner with the next route whose scores actually
differ and name the first criterion that separates them:

> Route B has the fewest Severe miles: 0.0 mi vs 12.5 mi on Route A.

> Route A has the shortest travel time: 17h 46m vs 19h 54m on Route B.

### Advisories

Sometimes the best option is still bad. The response then carries an advisory that the UI shows as a warning:

- the recommended route has any No Travel miles → _every_ route crosses No Travel conditions, so delay departure
- the recommended route has Severe miles → consider delaying departure
- part of the trip is beyond the forecast → its risk could not be assessed

## 6. Heatmap

**Files:** `domain/corridor.py`, `services/trip_planner.py`

The heatmap covers a corridor around all three routes. Its half-width is 6% of the longest route's length, kept
between 15 and 60 miles. We lay a regular grid over that area and keep only cells within the corridor. The cell
size starts at about `sqrt(corridor area / 260)` and never goes below 8 miles. If there are still too many cells, it
grows until there are no more than 260. That keeps a cross-country trip to the same number of weather lookups as a
short one.

For every cell we return 49 hourly values (departure hour, then +1h … +48h) for the risk level (with the driver's
load rules applied) and for raw wind, rain and snow. The heatmap uses the same forecast request as the checkpoints,
so it adds almost nothing to response time.
