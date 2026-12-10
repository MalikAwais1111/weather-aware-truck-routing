"""Builds the grid of weather cells covering the trip corridor, used for the heatmap."""

import math
from dataclasses import dataclass

from .geo import MILES_PER_DEGREE_LAT, Coordinate, cumulative_miles, haversine_miles, resample

MIN_CORRIDOR_MILES = 15.0
MAX_CORRIDOR_MILES = 60.0
CORRIDOR_SHARE_OF_LENGTH = 0.06
MIN_CELL_MILES = 8.0


@dataclass(frozen=True)
class CorridorGrid:
    cells: list[Coordinate]
    cell_size_lat: float
    cell_size_lon: float
    corridor_miles: float


def corridor_half_width(route_length_miles: float) -> float:
    return min(MAX_CORRIDOR_MILES, max(MIN_CORRIDOR_MILES, route_length_miles * CORRIDOR_SHARE_OF_LENGTH))


def build_corridor_grid(routes: list[list[Coordinate]], max_cells: int = 260) -> CorridorGrid:
    """A regular lat/lon grid restricted to cells within the corridor around any route.

    The cell size grows with trip length so the number of weather lookups stays bounded,
    but never drops below the resolution of the underlying forecast models.
    """
    routes = [route for route in routes if len(route) >= 2]
    if not routes:
        raise ValueError("at least one route with two or more points is required")

    longest = max(cumulative_miles(route)[-1] for route in routes)
    corridor = corridor_half_width(longest)
    spacing = max(MIN_CELL_MILES, math.sqrt(longest * 2 * corridor * 1.5 / max_cells))
    all_points = [point for route in routes for point in route]
    origin = (min(lat for lat, _ in all_points), min(lon for _, lon in all_points))
    mid_lat = sum(lat for lat, _ in all_points) / len(all_points)

    for _ in range(6):
        grid = _grid_for_spacing(routes, origin, mid_lat, spacing, corridor)
        if len(grid.cells) <= max_cells:
            return grid
        spacing *= math.sqrt(len(grid.cells) / max_cells) * 1.05
    return grid


def _grid_for_spacing(
    routes: list[list[Coordinate]],
    origin: Coordinate,
    mid_lat: float,
    spacing: float,
    corridor: float,
) -> CorridorGrid:
    lat_step = spacing / MILES_PER_DEGREE_LAT
    lon_step = spacing / (MILES_PER_DEGREE_LAT * math.cos(math.radians(mid_lat)))
    reach = corridor + spacing / 2
    radius_in_cells = math.ceil(reach / spacing) + 1

    selected: set[tuple[int, int]] = set()
    for route in routes:
        for lat, lon in resample(route, spacing / 2):
            row = math.floor((lat - origin[0]) / lat_step)
            column = math.floor((lon - origin[1]) / lon_step)
            for i in range(row - radius_in_cells, row + radius_in_cells + 1):
                for j in range(column - radius_in_cells, column + radius_in_cells + 1):
                    if (i, j) in selected:
                        continue
                    center = (origin[0] + (i + 0.5) * lat_step, origin[1] + (j + 0.5) * lon_step)
                    if haversine_miles(center, (lat, lon)) <= reach:
                        selected.add((i, j))

    cells = [(origin[0] + (i + 0.5) * lat_step, origin[1] + (j + 0.5) * lon_step) for i, j in sorted(selected)]
    return CorridorGrid(cells=cells, cell_size_lat=lat_step, cell_size_lon=lon_step, corridor_miles=corridor)
