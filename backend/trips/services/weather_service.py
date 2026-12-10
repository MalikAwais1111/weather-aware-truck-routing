"""Fetches hourly forecasts for many points at once, with de-duplication and caching."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from django.core.cache import cache as default_cache

from trips.clients.open_meteo import OpenMeteoClient
from trips.domain.forecast import HourlyForecast
from trips.domain.geo import Coordinate

SNAP_DEGREES = 0.05
BATCH_SIZE = 100
MAX_PARALLEL_REQUESTS = 4


def snap(coordinate: Coordinate) -> Coordinate:
    """Round to a ~3 mile lattice, close to the resolution of the forecast models.

    Nearby checkpoints and heatmap cells then share one lookup, which keeps us well
    inside the weather API's rate limits on long trips.
    """
    lat, lon = coordinate
    return (
        round(round(lat / SNAP_DEGREES) * SNAP_DEGREES, 4),
        round(round(lon / SNAP_DEGREES) * SNAP_DEGREES, 4),
    )


class WeatherService:
    def __init__(self, client: OpenMeteoClient, cache_seconds: int, cache=default_cache):
        self._client = client
        self._cache_seconds = cache_seconds
        self._cache = cache

    def forecasts_for(self, coordinates: list[Coordinate], start: datetime, end: datetime) -> list[HourlyForecast]:
        """One forecast per input coordinate, in the same order."""
        snapped = [snap(coordinate) for coordinate in coordinates]
        unique = list(dict.fromkeys(snapped))
        keys = {point: self._cache_key(point, start, end) for point in unique}

        cached = self._cache.get_many(list(keys.values()))
        found = {point: cached[key] for point, key in keys.items() if key in cached}
        missing = [point for point in unique if point not in found]

        if missing:
            fetched = self._fetch(missing, start, end)
            found.update(fetched)
            self._cache.set_many({keys[point]: forecast for point, forecast in fetched.items()}, self._cache_seconds)

        return [found[point] for point in snapped]

    def _fetch(self, points: list[Coordinate], start: datetime, end: datetime) -> dict[Coordinate, HourlyForecast]:
        batches = [points[index : index + BATCH_SIZE] for index in range(0, len(points), BATCH_SIZE)]
        with ThreadPoolExecutor(max_workers=MAX_PARALLEL_REQUESTS) as executor:
            results = executor.map(lambda batch: self._client.hourly(batch, start, end), batches)
            forecasts = [forecast for batch_result in results for forecast in batch_result]
        return dict(zip(points, forecasts))

    @staticmethod
    def _cache_key(point: Coordinate, start: datetime, end: datetime) -> str:
        return f"forecast:{point[0]}:{point[1]}:{start:%Y%m%d%H}:{end:%Y%m%d%H}"
