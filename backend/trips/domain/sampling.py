"""Places checkpoints along a route and works out when the truck reaches each of them."""

from dataclasses import dataclass

from .geo import Coordinate, cumulative_miles, interpolate


@dataclass(frozen=True)
class RoutePath:
    coordinates: list[Coordinate]
    segment_seconds: list[float]
    duration_seconds: float


@dataclass(frozen=True)
class CheckpointPosition:
    mile: float
    coordinate: Coordinate
    offset_seconds: float


def checkpoint_positions(path: RoutePath, interval_miles: float) -> list[CheckpointPosition]:
    """Checkpoints every ``interval_miles`` from the origin, plus one at the destination.

    Travel time to each checkpoint comes from the router's per-segment durations, so a stretch
    of slow city driving delays later checkpoints realistically instead of assuming constant speed.
    """
    if interval_miles <= 0:
        raise ValueError("interval_miles must be positive")
    coordinates = path.coordinates
    miles = cumulative_miles(coordinates)
    seconds = _cumulative_seconds(path, miles)
    total_miles = miles[-1]

    targets = [step * interval_miles for step in range(int(total_miles // interval_miles) + 1)]
    if total_miles - targets[-1] > 0.05 * interval_miles or len(targets) == 1:
        targets.append(total_miles)
    else:
        targets[-1] = total_miles

    positions = []
    index = 0
    for target in targets:
        while index < len(miles) - 2 and miles[index + 1] < target:
            index += 1
        span = miles[index + 1] - miles[index]
        fraction = 0.0 if span == 0 else min(1.0, max(0.0, (target - miles[index]) / span))
        positions.append(
            CheckpointPosition(
                mile=target,
                coordinate=interpolate(coordinates[index], coordinates[index + 1], fraction),
                offset_seconds=seconds[index] + (seconds[index + 1] - seconds[index]) * fraction,
            )
        )
    return positions


def _cumulative_seconds(path: RoutePath, miles: list[float]) -> list[float]:
    """Cumulative travel time per vertex, scaled so the final value equals the route duration.

    Routers report turn and signal penalties in the route total but not in per-segment values,
    so the raw sum is slightly short. If segment data is missing, time is spread by distance.
    """
    expected = len(path.coordinates) - 1
    raw_total = sum(path.segment_seconds)
    if len(path.segment_seconds) != expected or raw_total <= 0:
        total_miles = miles[-1] or 1.0
        return [path.duration_seconds * mile / total_miles for mile in miles]

    scale = path.duration_seconds / raw_total
    totals = [0.0]
    for segment in path.segment_seconds:
        totals.append(totals[-1] + segment * scale)
    return totals
