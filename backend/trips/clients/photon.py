"""Client for the Photon geocoder (OpenStreetMap data), used for place autocomplete."""

from dataclasses import dataclass

import requests

from .http import get_json

SERVICE_NAME = "Geocoding service"
LABEL_FIELDS = ("name", "city", "state", "country")


@dataclass(frozen=True)
class Place:
    label: str
    lat: float
    lon: float


class PhotonClient:
    def __init__(self, base_url: str, session: requests.Session):
        self._base_url = base_url.rstrip("/")
        self._session = session

    def search(self, query: str, limit: int = 6) -> list[Place]:
        params = {"q": query, "limit": limit, "lang": "en"}
        payload = get_json(self._session, SERVICE_NAME, f"{self._base_url}/api/", params)
        places: list[Place] = []
        seen_labels: set[str] = set()
        for feature in payload.get("features", []):
            place = _to_place(feature)
            if place.label not in seen_labels:
                seen_labels.add(place.label)
                places.append(place)
        return places


def _to_place(feature: dict) -> Place:
    properties = feature.get("properties", {})
    parts: list[str] = []
    for field in LABEL_FIELDS:
        value = properties.get(field)
        if value and value not in parts:
            parts.append(value)
    lon, lat = feature["geometry"]["coordinates"]
    return Place(label=", ".join(parts), lat=lat, lon=lon)
