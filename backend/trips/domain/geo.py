"""Small spherical-geometry helpers. Points are ``(lat, lon)`` tuples in degrees."""

import math
from bisect import bisect_left, bisect_right
from itertools import pairwise

EARTH_RADIUS_MILES = 3958.8
MILES_PER_DEGREE_LAT = 69.0

Coordinate = tuple[float, float]


def haversine_miles(a: Coordinate, b: Coordinate) -> float:
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(min(1.0, math.sqrt(h)))


def interpolate(a: Coordinate, b: Coordinate, fraction: float) -> Coordinate:
    """Linear interpolation; accurate enough for the short segments of a road polyline."""
    return (a[0] + (b[0] - a[0]) * fraction, a[1] + (b[1] - a[1]) * fraction)


def cumulative_miles(points: list[Coordinate]) -> list[float]:
    totals = [0.0]
    for previous, current in pairwise(points):
        totals.append(totals[-1] + haversine_miles(previous, current))
    return totals


def resample(points: list[Coordinate], spacing_miles: float) -> list[Coordinate]:
    """Return points spaced roughly ``spacing_miles`` apart along the polyline, endpoints included."""
    if len(points) < 2:
        return list(points)
    distances = cumulative_miles(points)
    total = distances[-1]
    targets = [step * spacing_miles for step in range(int(total // spacing_miles) + 1)]
    if total - targets[-1] > 1e-9:
        targets.append(total)
    return [point_at_distance(points, distances, target) for target in targets]


def point_at_distance(points: list[Coordinate], distances: list[float], target: float) -> Coordinate:
    index = _segment_index(distances, target)
    start, end = distances[index], distances[index + 1]
    fraction = 0.0 if end == start else (target - start) / (end - start)
    return interpolate(points[index], points[index + 1], fraction)


def offset_point(origin: Coordinate, north_miles: float, east_miles: float) -> Coordinate:
    lat, lon = origin
    lat_offset = north_miles / MILES_PER_DEGREE_LAT
    lon_offset = east_miles / (MILES_PER_DEGREE_LAT * max(math.cos(math.radians(lat)), 0.01))
    return (lat + lat_offset, lon + lon_offset)


def thin_polyline(points: list[Coordinate], min_spacing_miles: float) -> list[Coordinate]:
    """Drop vertices closer than ``min_spacing_miles`` to the last kept one, keeping both ends."""
    if len(points) <= 2:
        return list(points)
    kept = [points[0]]
    for point in points[1:-1]:
        if haversine_miles(kept[-1], point) >= min_spacing_miles:
            kept.append(point)
    kept.append(points[-1])
    return kept


def slice_polyline(
    points: list[Coordinate], distances: list[float], start_mile: float, end_mile: float
) -> list[Coordinate]:
    """The part of the polyline between two distances, with interpolated end points."""
    inner = points[bisect_right(distances, start_mile) : bisect_left(distances, end_mile)]
    return [
        point_at_distance(points, distances, start_mile),
        *inner,
        point_at_distance(points, distances, end_mile),
    ]


def _segment_index(distances: list[float], target: float) -> int:
    return min(max(bisect_right(distances, target) - 1, 0), len(distances) - 2)
