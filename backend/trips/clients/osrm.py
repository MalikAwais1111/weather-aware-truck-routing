"""Client for an OSRM routing server (the public demo server by default)."""

import requests

from trips.domain.geo import Coordinate
from trips.domain.sampling import RoutePath
from trips.exceptions import ExternalServiceError, RouteNotFoundError

from .http import get_json

SERVICE_NAME = "Routing service"


class OsrmClient:
    def __init__(self, base_url: str, session: requests.Session):
        self._base_url = base_url.rstrip("/")
        self._session = session

    def routes(self, waypoints: list[Coordinate], alternatives: int = 0) -> list[RoutePath]:
        """Driving routes through ``waypoints``. OSRM only offers alternatives for two-point requests."""
        path = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in waypoints)
        params = {
            "overview": "full",
            "geometries": "geojson",
            "annotations": "duration",
            "steps": "false",
            "alternatives": str(alternatives) if alternatives else "false",
        }
        payload = get_json(self._session, SERVICE_NAME, f"{self._base_url}/route/v1/driving/{path}", params)

        code = payload.get("code")
        if code in ("NoRoute", "NoSegment"):
            raise RouteNotFoundError("No drivable route connects these locations.")
        if code != "Ok":
            raise ExternalServiceError(SERVICE_NAME, payload.get("message", code or "unknown error"))
        return [_to_route_path(route) for route in payload.get("routes", [])]


def _to_route_path(route: dict) -> RoutePath:
    coordinates = [(lat, lon) for lon, lat in route["geometry"]["coordinates"]]
    segment_seconds = [
        duration for leg in route.get("legs", []) for duration in leg.get("annotation", {}).get("duration", [])
    ]
    return RoutePath(
        coordinates=coordinates,
        segment_seconds=segment_seconds,
        duration_seconds=float(route["duration"]),
    )
