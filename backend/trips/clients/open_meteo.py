"""Client for the Open-Meteo hourly forecast API."""

from datetime import UTC, datetime

import requests

from trips.domain.forecast import HourlyForecast
from trips.domain.geo import Coordinate
from trips.exceptions import ExternalServiceError

from .http import get_json

SERVICE_NAME = "Weather service"
HOURLY_VARIABLES = "wind_speed_10m,rain,showers,snowfall"
TIME_FORMAT = "%Y-%m-%dT%H:%M"


class OpenMeteoClient:
    def __init__(self, base_url: str, session: requests.Session, api_key: str = ""):
        self._base_url = base_url.rstrip("/")
        self._session = session
        self._api_key = api_key

    def hourly(self, coordinates: list[Coordinate], start: datetime, end: datetime) -> list[HourlyForecast]:
        """Hourly forecasts for ``coordinates`` between ``start`` and ``end`` (UTC, whole hours).

        Coordinates are sent at 0.01° (~1 km), finer than the forecast models, which keeps the
        request URL short enough for upstream proxies. Rain is reported as ``rain + showers``
        because Open-Meteo splits large-scale and convective rain, and both are rain for a driver.
        Snowfall is in inches of snow per hour.
        """
        params = {
            "latitude": ",".join(f"{lat:.2f}" for lat, _ in coordinates),
            "longitude": ",".join(f"{lon:.2f}" for _, lon in coordinates),
            "hourly": HOURLY_VARIABLES,
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "GMT",
            "start_hour": start.astimezone(UTC).strftime(TIME_FORMAT),
            "end_hour": end.astimezone(UTC).strftime(TIME_FORMAT),
        }
        if self._api_key:
            params["apikey"] = self._api_key

        payload = get_json(self._session, SERVICE_NAME, f"{self._base_url}/v1/forecast", params)
        if isinstance(payload, dict) and payload.get("error"):
            raise ExternalServiceError(SERVICE_NAME, payload.get("reason", "request rejected"))

        locations = payload if isinstance(payload, list) else [payload]
        if len(locations) != len(coordinates):
            raise ExternalServiceError(SERVICE_NAME, "response did not cover every requested location")
        return [_to_forecast(location["hourly"]) for location in locations]


def _to_forecast(hourly: dict) -> HourlyForecast:
    start = datetime.strptime(hourly["time"][0], TIME_FORMAT).replace(tzinfo=UTC)
    rain = [
        None if rain_value is None else rain_value + (showers_value or 0.0)
        for rain_value, showers_value in zip(hourly["rain"], hourly["showers"])
    ]
    return HourlyForecast(
        start=start,
        wind_mph=hourly["wind_speed_10m"],
        rain_in_per_hr=rain,
        snow_in_per_hr=hourly["snowfall"],
    )
