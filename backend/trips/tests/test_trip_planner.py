from datetime import timedelta

import pytest

from trips.domain.forecast import ForecastLookup
from trips.domain.risk import RiskLevel
from trips.services.trip_planner import HEATMAP_HOURS, TripPlanner, TripRequest

from .factories import START, constant_forecast, straight_path

FAST_STORMY_ROUTE = straight_path(start=(40.0, -100.0), end=(40.0, -99.0), duration_seconds=3600)
SLOW_CALM_ROUTE = straight_path(start=(40.0, -100.0), end=(40.0, -99.0), duration_seconds=5400)
SLOW_CALM_ROUTE = SLOW_CALM_ROUTE.__class__(
    coordinates=[(lat - 0.5, lon) for lat, lon in SLOW_CALM_ROUTE.coordinates],
    segment_seconds=SLOW_CALM_ROUTE.segment_seconds,
    duration_seconds=SLOW_CALM_ROUTE.duration_seconds,
)


class FakeRouter:
    def __init__(self):
        self.calls = 0

    def routes(self, waypoints, alternatives=0):
        self.calls += 1
        return [FAST_STORMY_ROUTE, SLOW_CALM_ROUTE, SLOW_CALM_ROUTE]


def fake_weather(points, start):
    """Stormy north of latitude 39.75, calm to the south, like a browser would send it back."""
    stormy = constant_forecast(wind=40, start=start)
    calm = constant_forecast(wind=5, start=start)
    return ForecastLookup({point: stormy if point[0] > 39.75 else calm for point in points})


def trip_request(load_lbs):
    return TripRequest(
        origin=(40.0, -100.0),
        destination=(40.0, -99.0),
        departure=START + timedelta(minutes=30),
        load_lbs=load_lbs,
        interval_miles=10,
    )


def plan(load_lbs):
    planner = TripPlanner(FakeRouter())
    request = trip_request(load_lbs)
    forecast_request = planner.forecast_request(request)
    return planner.plan(request, fake_weather(forecast_request.points, forecast_request.start)), forecast_request


def test_heavy_load_avoids_the_windy_route():
    result, _ = plan(load_lbs=45_000)

    fast, slow, _ = result.routes
    assert fast.summary.max_level == RiskLevel.SEVERE
    assert slow.is_recommended
    assert result.recommended_route_id == "route-2"
    assert result.recommendation_reason.startswith("Route B has the fewest Severe miles")


def test_light_load_takes_the_faster_route_when_risk_is_only_high():
    result, _ = plan(load_lbs=10_000)

    fast, slow, _ = result.routes
    assert fast.summary.max_level == RiskLevel.HIGH
    assert slow.is_recommended
    assert result.recommendation_reason.startswith("Route B has the fewest High miles")


def test_checkpoint_etas_follow_departure_time():
    result, _ = plan(load_lbs=10_000)

    route = result.routes[0]
    assert route.checkpoints[0].eta == START + timedelta(minutes=30)
    assert route.checkpoints[-1].eta == route.arrival == START + timedelta(minutes=90)
    assert [cp.assessment.level for cp in route.checkpoints] == [RiskLevel.HIGH] * len(route.checkpoints)


def test_segments_cover_the_route_end_to_end():
    route = plan(load_lbs=10_000)[0].routes[1]

    assert route.segments[0].start_mile == 0
    assert route.segments[-1].end_mile == pytest.approx(route.distance_miles)
    assert route.segments[0].coordinates[0] == pytest.approx(route.checkpoints[0].coordinate)


def test_heatmap_spans_48_hours_from_the_departure_hour():
    result, forecast_request = plan(load_lbs=10_000)

    heatmap = result.heatmap
    assert heatmap.start == START
    assert (forecast_request.start, forecast_request.end) == (START, START + timedelta(hours=HEATMAP_HOURS + 2))
    assert heatmap.cells
    assert all(len(cell.risk) == HEATMAP_HOURS + 1 for cell in heatmap.cells)
    assert {cell.risk[0] for cell in heatmap.cells} <= {RiskLevel.LOW, RiskLevel.HIGH}


def test_forecast_points_are_snapped_and_unique():
    _, forecast_request = plan(load_lbs=10_000)

    points = forecast_request.points
    assert len(points) == len(set(points))
    assert (40.0, -100.0) in points
    assert all(round(lat / 0.05, 6).is_integer() and round(lon / 0.05, 6).is_integer() for lat, lon in points)


def test_routes_are_fetched_once_for_both_planning_steps():
    router = FakeRouter()
    planner = TripPlanner(router)
    request = trip_request(10_000)

    forecast_request = planner.forecast_request(request)
    planner.plan(request, fake_weather(forecast_request.points, forecast_request.start))

    assert router.calls == 1


def test_points_without_forecasts_are_reported_as_unknown():
    planner = TripPlanner(FakeRouter())

    result = planner.plan(trip_request(10_000), ForecastLookup({}))

    route = result.routes[0]
    assert route.summary.unknown_miles == pytest.approx(route.distance_miles)
    assert result.advisory.startswith("Part of the trip")
    assert all(risk is None for cell in result.heatmap.cells for risk in cell.risk)
