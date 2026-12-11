"""Finds distinct route options between two points.

The public OSRM server often returns fewer than three alternatives. When that happens we ask
for routes forced through a via point offset to either side of the trip's midpoint, and keep
the ones that are genuinely different and not unreasonably slow.
"""

import math
from concurrent.futures import ThreadPoolExecutor

from trips.clients.osrm import OsrmClient
from trips.domain.geo import Coordinate, haversine_miles, interpolate, offset_point, resample
from trips.domain.sampling import RoutePath
from trips.exceptions import RouteNotFoundError

DETOUR_OFFSETS = (0.2, -0.2, 0.35, -0.35)
MAX_DURATION_RATIO = 1.6
MAX_SHARED_FRACTION = 0.8
OVERLAP_CELL_DEGREES = 0.02


def find_route_options(
    router: OsrmClient, origin: Coordinate, destination: Coordinate, count: int = 3
) -> list[RoutePath]:
    routes = router.routes([origin, destination], alternatives=count)
    if not routes:
        raise RouteNotFoundError("No drivable route connects these locations.")
    if len(routes) >= count:
        return routes[:count]

    fastest = min(route.duration_seconds for route in routes)
    for candidate in _detour_candidates(router, origin, destination):
        if candidate.duration_seconds > fastest * MAX_DURATION_RATIO:
            continue
        if any(_shared_fraction(candidate, existing) > MAX_SHARED_FRACTION for existing in routes):
            continue
        routes.append(candidate)
        if len(routes) == count:
            break
    return routes


def detour_points(origin: Coordinate, destination: Coordinate) -> list[Coordinate]:
    """Via points on the perpendicular bisector of the straight line between origin and destination."""
    midpoint = interpolate(origin, destination, 0.5)
    straight_miles = haversine_miles(origin, destination)
    north = destination[0] - origin[0]
    east = (destination[1] - origin[1]) * math.cos(math.radians(midpoint[0]))
    length = math.hypot(north, east) or 1.0
    perpendicular_north, perpendicular_east = -east / length, north / length
    return [
        offset_point(
            midpoint, perpendicular_north * share * straight_miles, perpendicular_east * share * straight_miles
        )
        for share in DETOUR_OFFSETS
    ]


def _detour_candidates(router: OsrmClient, origin: Coordinate, destination: Coordinate) -> list[RoutePath]:
    def route_via(via: Coordinate) -> RoutePath | None:
        try:
            routes = router.routes([origin, via, destination])
        except RouteNotFoundError:
            return None
        return routes[0] if routes else None

    vias = detour_points(origin, destination)
    with ThreadPoolExecutor(max_workers=len(vias)) as executor:
        return [route for route in executor.map(route_via, vias) if route is not None]


def _shared_fraction(candidate: RoutePath, existing: RoutePath) -> float:
    """Share of the candidate's length that runs along the existing route."""
    occupied = {_cell(point) for point in resample(existing.coordinates, 0.5)}
    samples = resample(candidate.coordinates, 1.0)
    shared = sum(1 for point in samples if _is_near(point, occupied))
    return shared / len(samples)


def _is_near(point: Coordinate, occupied: set[tuple[int, int]]) -> bool:
    row, column = _cell(point)
    return any((row + d_row, column + d_column) in occupied for d_row in (-1, 0, 1) for d_column in (-1, 0, 1))


def _cell(point: Coordinate) -> tuple[int, int]:
    return (math.floor(point[0] / OVERLAP_CELL_DEGREES), math.floor(point[1] / OVERLAP_CELL_DEGREES))
