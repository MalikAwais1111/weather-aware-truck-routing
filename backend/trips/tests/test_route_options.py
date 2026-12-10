import pytest

from trips.exceptions import RouteNotFoundError
from trips.services.route_options import detour_points, find_route_options

from .factories import straight_path

ORIGIN = (40.0, -100.0)
DESTINATION = (40.0, -98.0)


class FakeRouter:
    def __init__(self, direct, via_routes=None):
        self.direct = direct
        self.via_routes = via_routes or {}
        self.calls = []

    def routes(self, waypoints, alternatives=0):
        self.calls.append(waypoints)
        if len(waypoints) == 2:
            return list(self.direct)
        route = self.via_routes.get(len(self.calls) - 2)
        if route is None:
            raise RouteNotFoundError("no road")
        return [route]


def north_path(lat, duration=3600):
    return straight_path(start=(lat, -100.0), end=(lat, -98.0), duration_seconds=duration)


def test_returns_router_alternatives_when_there_are_enough():
    routes = [north_path(40.0), north_path(40.5), north_path(41.0), north_path(41.5)]
    router = FakeRouter(routes)

    assert find_route_options(router, ORIGIN, DESTINATION) == routes[:3]
    assert len(router.calls) == 1


def test_fills_missing_options_with_distinct_detours():
    detours = {0: north_path(40.6, 4000), 1: north_path(39.4, 4200), 2: north_path(41.0), 3: north_path(39.0)}
    router = FakeRouter([north_path(40.0)], detours)

    routes = find_route_options(router, ORIGIN, DESTINATION)

    assert routes[1:] == [detours[0], detours[1]]


def test_skips_detours_that_are_too_slow_or_duplicate_an_existing_route():
    detours = {0: north_path(40.0, 3700), 1: north_path(39.4, 9000), 2: north_path(41.0, 4000)}
    router = FakeRouter([north_path(40.0)], detours)

    routes = find_route_options(router, ORIGIN, DESTINATION)

    assert routes[1:] == [detours[2]]


def test_raises_when_no_route_exists():
    with pytest.raises(RouteNotFoundError):
        find_route_options(FakeRouter([]), ORIGIN, DESTINATION)


def test_detour_points_sit_either_side_of_the_trip():
    points = detour_points(ORIGIN, DESTINATION)

    assert min(points[0][0], points[1][0]) < ORIGIN[0] < max(points[0][0], points[1][0])
    assert all(p[1] == pytest.approx(-99.0) for p in points)
