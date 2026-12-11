from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from trips.api import views
from trips.clients.photon import Place
from trips.exceptions import ExternalServiceError, RouteNotFoundError
from trips.services.trip_planner import TripPlanner

from .test_trip_planner import FakeRouter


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


def weather_payload(points, start_time, wind_north=40.0, hours=60):
    return {
        "start_time": start_time,
        "points": [
            {
                "lat": lat,
                "lon": lon,
                "wind_mph": [wind_north if lat > 39.75 else 5.0] * hours,
                "rain_in_per_hr": [0.0] * hours,
                "snow_in_per_hr": [0.0] * hours,
            }
            for lat, lon in points
        ],
    }


@pytest.fixture
def fake_planner(monkeypatch):
    planner = TripPlanner(FakeRouter())
    monkeypatch.setattr(views, "build_trip_planner", lambda: planner)
    return planner


def test_health(client):
    assert client.get("/api/health/").json() == {"status": "ok"}


def test_place_search_returns_results(client, monkeypatch):
    monkeypatch.setattr(views.PhotonClient, "search", lambda self, q: [Place("Denver, Colorado", 39.7, -104.9)])

    response = client.get("/api/places/", {"q": "Denver"})

    assert response.status_code == 200
    assert response.json() == {"results": [{"label": "Denver, Colorado", "lat": 39.7, "lon": -104.9}]}


def test_place_search_requires_three_characters(client):
    assert client.get("/api/places/", {"q": "De"}).status_code == 400


def test_forecast_points_lists_the_weather_the_browser_must_fetch(client, fake_planner):
    response = client.post("/api/trips/forecast-points/", plan_payload(), format="json")

    assert response.status_code == 200
    body = response.json()
    assert body["start_time"].endswith(":00:00Z")
    assert body["end_time"] > body["start_time"]
    assert [40.0, -100.0] in body["points"]


def test_trip_plan_scores_routes_with_the_forecasts_it_receives(client, fake_planner):
    points = client.post("/api/trips/forecast-points/", plan_payload(), format="json").json()
    payload = plan_payload(weather=weather_payload(points["points"], points["start_time"]))

    response = client.post("/api/trips/plan/", payload, format="json")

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
    "point",
    [
        {"wind_mph": [1.0, 2.0]},
        {"wind_mph": ["fast"]},
        {"wind_mph": [True]},
        {"rain_in_per_hr": "0.1"},
    ],
)
def test_trip_plan_rejects_malformed_forecasts(client, point):
    weather = weather_payload([[40.0, -100.0]], "2026-01-01T12:00:00Z", hours=1)
    weather["points"][0].update(point)

    response = client.post("/api/trips/plan/", plan_payload(weather=weather), format="json")

    assert response.status_code == 400
    assert "weather" in response.json()


def test_trip_plan_requires_forecasts(client):
    response = client.post("/api/trips/plan/", plan_payload(), format="json")

    assert response.status_code == 400
    assert "weather" in response.json()


@pytest.mark.parametrize(
    ("override", "field"),
    [
        ({"departure_time": "2001-01-01T00:00:00Z"}, "departure_time"),
        ({"load_weight_lbs": -5}, "load_weight_lbs"),
        ({"sample_interval_miles": 15}, "sample_interval_miles"),
        ({"destination": {"label": "Same", "lat": 40.0, "lon": -100.0}}, "destination"),
    ],
)
def test_trip_validation(client, override, field):
    response = client.post("/api/trips/forecast-points/", plan_payload(**override), format="json")

    assert response.status_code == 400
    assert field in response.json()


def test_departure_too_far_ahead_is_rejected(client):
    late = (timezone.now() + timedelta(days=8)).isoformat()

    response = client.post("/api/trips/forecast-points/", plan_payload(departure_time=late), format="json")

    assert response.status_code == 400


@pytest.mark.parametrize(
    ("error", "status_code"),
    [(RouteNotFoundError("No drivable route."), 422), (ExternalServiceError("Weather service", "down"), 502)],
)
def test_service_errors_are_mapped_to_status_codes(client, monkeypatch, error, status_code):
    class FailingPlanner:
        def forecast_request(self, request):
            raise error

    monkeypatch.setattr(views, "build_trip_planner", FailingPlanner)

    response = client.post("/api/trips/forecast-points/", plan_payload(), format="json")

    assert response.status_code == status_code
    assert response.json()["detail"] == str(error)
