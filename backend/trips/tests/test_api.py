from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from trips.api import views
from trips.clients.photon import Place
from trips.exceptions import ExternalServiceError, RouteNotFoundError
from trips.services.trip_planner import TripPlanner

from .test_trip_planner import FakeRouter, FakeWeather


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    cache.clear()


@pytest.fixture
def client(settings):
    settings.ALLOWED_HOSTS = ["testserver"]
    return APIClient()


def plan_payload(**overrides):
    payload = {
        "origin": {"label": "Origin", "lat": 40.0, "lon": -100.0},
        "destination": {"label": "Destination", "lat": 40.0, "lon": -99.0},
        "departure_time": (timezone.now() + timedelta(hours=1)).isoformat(),
        "load_weight_lbs": 42_000,
        "sample_interval_miles": 10,
    }
    payload.update(overrides)
    return payload


def test_health(client):
    assert client.get("/api/health/").json() == {"status": "ok"}


def test_place_search_returns_results(client, monkeypatch):
    monkeypatch.setattr(views.PhotonClient, "search", lambda self, q: [Place("Denver, Colorado", 39.7, -104.9)])

    response = client.get("/api/places/", {"q": "Denver"})

    assert response.status_code == 200
    assert response.json() == {"results": [{"label": "Denver, Colorado", "lat": 39.7, "lon": -104.9}]}


def test_place_search_requires_three_characters(client):
    assert client.get("/api/places/", {"q": "De"}).status_code == 400


def test_trip_plan_returns_routes_and_heatmap(client, monkeypatch):
    monkeypatch.setattr(views, "build_trip_planner", lambda: TripPlanner(FakeRouter(), FakeWeather()))

    response = client.post("/api/trips/plan/", plan_payload(), format="json")

    assert response.status_code == 200
    body = response.json()
    assert body["recommended_route_id"] == "route-2"
    assert len(body["routes"]) == 3
    route = body["routes"][0]
    assert set(route["risk_summary"]["miles_by_level"]) == {"low", "moderate", "high", "severe", "no_travel"}
    assert route["checkpoints"][0]["risk_level"] == "severe"
    assert route["checkpoints"][0]["eta"].endswith("Z")
    assert len(body["heatmap"]["cells"][0]["risk"]) == 49


@pytest.mark.parametrize(
    ("override", "field"),
    [
        ({"departure_time": "2001-01-01T00:00:00Z"}, "departure_time"),
        ({"load_weight_lbs": -5}, "load_weight_lbs"),
        ({"sample_interval_miles": 15}, "sample_interval_miles"),
        ({"destination": {"label": "Same", "lat": 40.0, "lon": -100.0}}, "destination"),
    ],
)
def test_trip_plan_validation(client, override, field):
    response = client.post("/api/trips/plan/", plan_payload(**override), format="json")

    assert response.status_code == 400
    assert field in response.json()


def test_departure_too_far_ahead_is_rejected(client):
    late = (timezone.now() + timedelta(days=8)).isoformat()

    response = client.post("/api/trips/plan/", plan_payload(departure_time=late), format="json")

    assert response.status_code == 400


@pytest.mark.parametrize(
    ("error", "status_code"),
    [(RouteNotFoundError("No drivable route."), 422), (ExternalServiceError("Weather service", "down"), 502)],
)
def test_trip_plan_maps_service_errors(client, monkeypatch, error, status_code):
    class FailingPlanner:
        def plan(self, request):
            raise error

    monkeypatch.setattr(views, "build_trip_planner", FailingPlanner)

    response = client.post("/api/trips/plan/", plan_payload(), format="json")

    assert response.status_code == status_code
    assert response.json()["detail"] == str(error)
