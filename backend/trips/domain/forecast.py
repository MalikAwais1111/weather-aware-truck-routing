"""Hourly forecast series for one location and lookup of the conditions at a given moment."""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from .geo import Coordinate
from .risk import WeatherSample

ONE_HOUR = timedelta(hours=1)
SNAP_DEGREES = 0.05


def snap(coordinate: Coordinate) -> Coordinate:
    """Round to a ~3 mile lattice, close to the resolution of the forecast models.

    Nearby checkpoints and heatmap cells then share one forecast, which keeps the number of
    weather lookups small on long trips.
    """
    lat, lon = coordinate
    return (
        round(round(lat / SNAP_DEGREES) * SNAP_DEGREES, 4),
        round(round(lon / SNAP_DEGREES) * SNAP_DEGREES, 4),
    )


@dataclass(frozen=True)
class HourlyForecast:
    start: datetime
    wind_mph: list[float | None]
    rain_in_per_hr: list[float | None]
    snow_in_per_hr: list[float | None]

    @property
    def hours(self) -> int:
        return len(self.wind_mph)

    def at(self, moment: datetime) -> WeatherSample | None:
        """Conditions when the truck is at the location.

        Wind is an instantaneous value, so the nearest hour is used. Rain and snow are totals for
        the hour *ending* at each timestamp, so the hour that contains ``moment`` is used.
        """
        elapsed_hours = (moment - self.start) / ONE_HOUR
        return self._sample(round(elapsed_hours), math.ceil(elapsed_hours))

    def _sample(self, wind_index: int, precipitation_index: int) -> WeatherSample | None:
        if not (0 <= wind_index < self.hours and 0 <= precipitation_index < self.hours):
            return None
        wind = self.wind_mph[wind_index]
        rain = self.rain_in_per_hr[precipitation_index]
        snow = self.snow_in_per_hr[precipitation_index]
        if wind is None or rain is None or snow is None:
            return None
        return WeatherSample(wind_mph=wind, rain_in_per_hr=rain, snow_in_per_hr=snow)


class ForecastLookup:
    """Forecasts for lattice points; any coordinate resolves to the forecast of its lattice point."""

    def __init__(self, forecasts: dict[Coordinate, HourlyForecast]):
        self._forecasts = {snap(point): forecast for point, forecast in forecasts.items()}

    def get(self, coordinate: Coordinate) -> HourlyForecast | None:
        return self._forecasts.get(snap(coordinate))
