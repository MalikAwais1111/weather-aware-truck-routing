from trips.domain.corridor import MIN_CORRIDOR_MILES, build_corridor_grid, corridor_half_width
from trips.domain.geo import haversine_miles, resample

from .factories import straight_path


def test_every_cell_is_inside_the_corridor():
    route = straight_path(end=(41.0, -95.0)).coordinates

    grid = build_corridor_grid([route])

    samples = resample(route, 2)
    cell_miles = grid.cell_size_lat * 69
    for cell in grid.cells:
        assert min(haversine_miles(cell, point) for point in samples) <= grid.corridor_miles + cell_miles


def test_cell_count_is_capped_for_long_routes():
    route = straight_path(start=(34.0, -118.0), end=(40.7, -74.0), points=200).coordinates

    grid = build_corridor_grid([route], max_cells=150)

    assert 0 < len(grid.cells) <= 150


def test_corridor_width_is_clamped():
    assert corridor_half_width(10) == MIN_CORRIDOR_MILES
    assert corridor_half_width(10_000) == 60
