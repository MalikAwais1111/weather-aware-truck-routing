import pytest

from trips.domain.geo import cumulative_miles
from trips.domain.sampling import RoutePath, checkpoint_positions

from .factories import straight_path


def test_checkpoints_are_spaced_by_interval_and_end_at_destination():
    path = straight_path()
    total = cumulative_miles(path.coordinates)[-1]

    positions = checkpoint_positions(path, 10)

    assert [round(p.mile) for p in positions[:-1]] == list(range(0, int(total), 10))
    assert positions[-1].mile == pytest.approx(total)
    assert positions[-1].coordinate == pytest.approx(path.coordinates[-1])


def test_checkpoint_offsets_follow_segment_durations():
    coordinates = [(40.0, -100.0), (40.0, -99.5), (40.0, -99.0)]
    path = RoutePath(coordinates=coordinates, segment_seconds=[300, 100], duration_seconds=800)
    half_way = cumulative_miles(coordinates)[1]

    positions = checkpoint_positions(path, half_way)

    assert [p.offset_seconds for p in positions] == pytest.approx([0, 600, 800])


def test_offsets_fall_back_to_distance_when_segment_data_is_missing():
    path = RoutePath(
        coordinates=[(40.0, -100.0), (40.0, -99.0)],
        segment_seconds=[],
        duration_seconds=1000,
    )
    total = cumulative_miles(path.coordinates)[-1]

    positions = checkpoint_positions(path, total / 4)

    assert [p.offset_seconds for p in positions] == pytest.approx([0, 250, 500, 750, 1000])


def test_short_route_still_has_origin_and_destination():
    positions = checkpoint_positions(straight_path(end=(40.0, -99.99)), 50)

    assert len(positions) == 2
    assert positions[0].mile == 0


def test_interval_must_be_positive():
    with pytest.raises(ValueError):
        checkpoint_positions(straight_path(), 0)
