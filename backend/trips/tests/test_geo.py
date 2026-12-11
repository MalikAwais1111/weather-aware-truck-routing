import pytest

from trips.domain.geo import cumulative_miles, haversine_miles, resample, slice_polyline, thin_polyline


def test_haversine_matches_known_distance():
    chicago = (41.8781, -87.6298)
    st_louis = (38.6270, -90.1994)

    assert haversine_miles(chicago, st_louis) == pytest.approx(262, abs=3)


def test_resample_includes_both_ends_and_respects_spacing():
    line = [(40.0, -100.0), (40.0, -99.0)]
    total = cumulative_miles(line)[-1]

    points = resample(line, 10)

    assert points[0] == line[0]
    assert points[-1] == pytest.approx(line[-1])
    assert len(points) == int(total // 10) + 2


def test_slice_polyline_interpolates_the_ends():
    line = [(40.0, -100.0), (40.0, -99.5), (40.0, -99.0)]
    distances = cumulative_miles(line)

    piece = slice_polyline(line, distances, distances[1] / 2, distances[2])

    assert piece[0][1] == pytest.approx(-99.75)
    assert piece[1] == line[1]
    assert piece[-1] == pytest.approx(line[-1])


def test_thin_polyline_keeps_ends_and_drops_close_points():
    line = [(40.0, -100.0), (40.0, -99.9999), (40.0, -99.5), (40.0, -99.4999)]

    assert thin_polyline(line, 1.0) == [line[0], line[2], line[3]]
