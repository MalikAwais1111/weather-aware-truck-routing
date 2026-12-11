from datetime import UTC, datetime

from trips.domain.forecast import HourlyForecast
from trips.domain.sampling import RoutePath

START = datetime(2026, 1, 1, 12, tzinfo=UTC)


def straight_path(
    start=(40.0, -100.0), end=(40.0, -99.0), points: int = 11, duration_seconds: float = 3600.0
) -> RoutePath:
    coordinates = [
        (start[0] + (end[0] - start[0]) * i / (points - 1), start[1] + (end[1] - start[1]) * i / (points - 1))
        for i in range(points)
    ]
    segment_seconds = [duration_seconds / (points - 1)] * (points - 1)
    return RoutePath(coordinates=coordinates, segment_seconds=segment_seconds, duration_seconds=duration_seconds)


def constant_forecast(wind=5.0, rain=0.0, snow=0.0, hours: int = 72, start: datetime = START) -> HourlyForecast:
    return HourlyForecast(
        start=start,
        wind_mph=[wind] * hours,
        rain_in_per_hr=[rain] * hours,
        snow_in_per_hr=[snow] * hours,
    )
