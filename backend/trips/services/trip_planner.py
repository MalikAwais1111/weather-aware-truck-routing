"""Plans a trip in two steps.

``forecast_request`` lists the weather points and hours a trip needs. The browser fetches those
forecasts from the weather API, so every visitor uses their own rate-limit quota, and sends them
back to ``plan``, which scores the routes, picks the recommendation and builds the heatmap.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from django.conf import settings
from django.core.cache import cache as default_cache

from trips.clients.http import build_session
from trips.clients.osrm import OsrmClient
from trips.domain.corridor import CorridorGrid, build_corridor_grid
from trips.domain.forecast import ForecastLookup, HourlyForecast, snap
from trips.domain.geo import Coordinate, cumulative_miles, slice_polyline, thin_polyline
from trips.domain.recommendation import (
    RiskSegment,
    RouteCandidate,
    RouteRiskSummary,
    ScoredCheckpoint,
    explain_recommendation,
    rank_routes,
    risk_segments,
    summarize,
)
from trips.domain.risk import RiskAssessment, RiskLevel, WeatherSample, assess
from trips.domain.sampling import CheckpointPosition, RoutePath, checkpoint_positions

from .route_options import find_route_options

HEATMAP_HOURS = 48
ROUTE_COUNT = 3
SEGMENT_POINT_SPACING_MILES = 0.25
ROUTE_LABELS = "ABCDEFGH"


@dataclass(frozen=True)
class TripRequest:
    origin: Coordinate
    destination: Coordinate
    departure: datetime
    load_lbs: float
    interval_miles: float


@dataclass(frozen=True)
class ForecastRequest:
    start: datetime
    end: datetime
    points: list[Coordinate]


@dataclass(frozen=True)
class TripLayout:
    """Everything about a trip that does not depend on the weather."""

    paths: list[RoutePath]
    positions_per_route: list[list[CheckpointPosition]]
    grid: CorridorGrid
    window_start: datetime
    window_end: datetime


@dataclass(frozen=True)
class PlannedCheckpoint:
    mile: float
    coordinate: Coordinate
    eta: datetime
    weather: WeatherSample | None
    assessment: RiskAssessment | None


@dataclass(frozen=True)
class PlannedSegment:
    start_mile: float
    end_mile: float
    level: RiskLevel | None
    coordinates: list[Coordinate]


@dataclass(frozen=True)
class PlannedRoute:
    id: str
    label: str
    rank: int
    is_recommended: bool
    distance_miles: float
    duration_seconds: float
    departure: datetime
    arrival: datetime
    summary: RouteRiskSummary
    checkpoints: list[PlannedCheckpoint]
    segments: list[PlannedSegment]


@dataclass(frozen=True)
class HeatmapCell:
    coordinate: Coordinate
    risk: list[int | None]
    wind_mph: list[float | None]
    rain_in_per_hr: list[float | None]
    snow_in_per_hr: list[float | None]


@dataclass(frozen=True)
class Heatmap:
    start: datetime
    hours: int
    cell_size_lat: float
    cell_size_lon: float
    cells: list[HeatmapCell]


@dataclass(frozen=True)
class TripPlan:
    request: TripRequest
    routes: list[PlannedRoute]
    recommended_route_id: str
    recommendation_reason: str
    advisory: str | None
    heatmap: Heatmap


class TripPlanner:
    def __init__(self, router: OsrmClient, cache=default_cache, cache_seconds: int = 900):
        self._router = router
        self._cache = cache
        self._cache_seconds = cache_seconds

    def forecast_request(self, request: TripRequest) -> ForecastRequest:
        layout = self._layout(request)
        coordinates = [position.coordinate for positions in layout.positions_per_route for position in positions]
        points = list(dict.fromkeys(snap(coordinate) for coordinate in coordinates + layout.grid.cells))
        return ForecastRequest(start=layout.window_start, end=layout.window_end, points=points)

    def plan(self, request: TripRequest, forecasts: ForecastLookup) -> TripPlan:
        layout = self._layout(request)
        checkpoints_per_route = [
            [_checkpoint(position, forecasts.get(position.coordinate), request) for position in positions]
            for positions in layout.positions_per_route
        ]
        segments_per_route = [
            risk_segments([ScoredCheckpoint(checkpoint.mile, _level(checkpoint)) for checkpoint in checkpoints])
            for checkpoints in checkpoints_per_route
        ]
        candidates = [
            RouteCandidate(
                f"route-{index + 1}", f"Route {ROUTE_LABELS[index]}", path.duration_seconds, summarize(segments)
            )
            for index, (path, segments) in enumerate(zip(layout.paths, segments_per_route))
        ]

        ranked = rank_routes(candidates)
        ranks = {candidate.route_id: position + 1 for position, candidate in enumerate(ranked)}
        best = ranked[0]

        routes = [
            PlannedRoute(
                id=candidate.route_id,
                label=candidate.label,
                rank=ranks[candidate.route_id],
                is_recommended=candidate.route_id == best.route_id,
                distance_miles=checkpoints[-1].mile,
                duration_seconds=path.duration_seconds,
                departure=request.departure,
                arrival=request.departure + timedelta(seconds=path.duration_seconds),
                summary=candidate.summary,
                checkpoints=checkpoints,
                segments=_planned_segments(path, segments),
            )
            for candidate, path, checkpoints, segments in zip(
                candidates, layout.paths, checkpoints_per_route, segments_per_route
            )
        ]
        return TripPlan(
            request=request,
            routes=routes,
            recommended_route_id=best.route_id,
            recommendation_reason=explain_recommendation(ranked),
            advisory=_advisory(best.summary),
            heatmap=_heatmap(layout.grid, forecasts, layout.window_start, request.load_lbs),
        )

    def _layout(self, request: TripRequest) -> TripLayout:
        paths = self._route_options(request.origin, request.destination)
        window_start, window_end = _forecast_window(request.departure, paths)
        return TripLayout(
            paths=paths,
            positions_per_route=[checkpoint_positions(path, request.interval_miles) for path in paths],
            grid=build_corridor_grid([path.coordinates for path in paths]),
            window_start=window_start,
            window_end=window_end,
        )

    def _route_options(self, origin: Coordinate, destination: Coordinate) -> list[RoutePath]:
        """Routes are cached so both planning steps work on the same geometry without asking OSRM twice."""
        key = "routes:{:.5f},{:.5f}:{:.5f},{:.5f}".format(*origin, *destination)
        paths = self._cache.get(key)
        if paths is None:
            paths = find_route_options(self._router, origin, destination, ROUTE_COUNT)
            self._cache.set(key, paths, self._cache_seconds)
        return paths


def build_trip_planner() -> TripPlanner:
    config = settings.TRUCK_ROUTING
    router = OsrmClient(config["OSRM_BASE_URL"], build_session())
    return TripPlanner(router, cache_seconds=config["ROUTE_CACHE_SECONDS"])


def _checkpoint(
    position: CheckpointPosition, forecast: HourlyForecast | None, request: TripRequest
) -> PlannedCheckpoint:
    eta = request.departure + timedelta(seconds=position.offset_seconds)
    weather = forecast.at(eta) if forecast else None
    return PlannedCheckpoint(
        mile=position.mile,
        coordinate=position.coordinate,
        eta=eta,
        weather=weather,
        assessment=assess(weather, request.load_lbs) if weather else None,
    )


def _level(checkpoint: PlannedCheckpoint) -> RiskLevel | None:
    return checkpoint.assessment.level if checkpoint.assessment else None


def _planned_segments(path: RoutePath, segments: list[RiskSegment]) -> list[PlannedSegment]:
    distances = cumulative_miles(path.coordinates)
    return [
        PlannedSegment(
            start_mile=segment.start_mile,
            end_mile=segment.end_mile,
            level=segment.level,
            coordinates=thin_polyline(
                slice_polyline(path.coordinates, distances, segment.start_mile, segment.end_mile),
                SEGMENT_POINT_SPACING_MILES,
            ),
        )
        for segment in segments
    ]


def _forecast_window(departure: datetime, paths: list[RoutePath]) -> tuple[datetime, datetime]:
    """Hours of forecast needed: the whole heatmap range and every route's full drive time."""
    longest_trip = timedelta(seconds=max(path.duration_seconds for path in paths))
    span = max(longest_trip, timedelta(hours=HEATMAP_HOURS))
    return _floor_hour(departure), _ceil_hour(departure + span) + timedelta(hours=1)


def _heatmap(grid: CorridorGrid, forecasts: ForecastLookup, start: datetime, load_lbs: float) -> Heatmap:
    cells = []
    for coordinate in grid.cells:
        forecast = forecasts.get(coordinate)
        samples = [
            forecast.at(start + timedelta(hours=hour)) if forecast else None for hour in range(HEATMAP_HOURS + 1)
        ]
        cells.append(
            HeatmapCell(
                coordinate=coordinate,
                risk=[int(assess(sample, load_lbs).level) if sample else None for sample in samples],
                wind_mph=[sample.wind_mph if sample else None for sample in samples],
                rain_in_per_hr=[sample.rain_in_per_hr if sample else None for sample in samples],
                snow_in_per_hr=[sample.snow_in_per_hr if sample else None for sample in samples],
            )
        )
    return Heatmap(
        start=start,
        hours=HEATMAP_HOURS,
        cell_size_lat=grid.cell_size_lat,
        cell_size_lon=grid.cell_size_lon,
        cells=cells,
    )


def _advisory(summary: RouteRiskSummary) -> str | None:
    if summary.miles_at(RiskLevel.NO_TRAVEL) > 0:
        return "Every route crosses No Travel conditions. Delay departure or wait for conditions to improve."
    if summary.miles_at(RiskLevel.SEVERE) > 0:
        return "Even the recommended route has Severe conditions. Consider delaying departure."
    if summary.unknown_miles > 0:
        return "Part of the trip is beyond the forecast range, so its risk could not be assessed."
    return None


def _floor_hour(moment: datetime) -> datetime:
    return moment.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def _ceil_hour(moment: datetime) -> datetime:
    floored = _floor_hour(moment)
    return floored if floored == moment else floored + timedelta(hours=1)
