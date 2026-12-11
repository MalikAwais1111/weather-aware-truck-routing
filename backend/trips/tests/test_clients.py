import time

import pytest
import requests
import responses

from trips.clients.http import build_session
from trips.clients.osrm import OsrmClient
from trips.clients.photon import PhotonClient
from trips.exceptions import ExternalServiceError, RouteNotFoundError

OSRM_URL = "https://osrm.test/route/v1/driving/-100.000000,40.000000;-99.000000,41.000000"


@responses.activate
def test_osrm_parses_geometry_and_segment_durations():
    responses.get(
        OSRM_URL,
        json={
            "code": "Ok",
            "routes": [
                {
                    "duration": 100.0,
                    "geometry": {"coordinates": [[-100.0, 40.0], [-99.5, 40.5], [-99.0, 41.0]]},
                    "legs": [{"annotation": {"duration": [40.0, 55.0]}}],
                }
            ],
        },
    )

    [route] = OsrmClient("https://osrm.test", build_session()).routes([(40.0, -100.0), (41.0, -99.0)], alternatives=3)

    assert route.coordinates == [(40.0, -100.0), (40.5, -99.5), (41.0, -99.0)]
    assert route.segment_seconds == [40.0, 55.0]
    assert route.duration_seconds == 100.0
    assert responses.calls[0].request.params["alternatives"] == "3"


@responses.activate
def test_osrm_no_route_raises_route_not_found():
    responses.get(OSRM_URL, json={"code": "NoRoute", "message": "Impossible route"}, status=400)

    with pytest.raises(RouteNotFoundError):
        OsrmClient("https://osrm.test", build_session()).routes([(40.0, -100.0), (41.0, -99.0)])


@responses.activate
def test_photon_builds_readable_labels_without_duplicates():
    feature = {
        "geometry": {"coordinates": [-104.98, 39.74]},
        "properties": {"name": "Denver", "city": "Denver", "state": "Colorado", "country": "United States"},
    }
    responses.get("https://geo.test/api/", json={"features": [feature, feature]})

    places = PhotonClient("https://geo.test", build_session()).search("Denver")

    assert len(places) == 1
    assert places[0].label == "Denver, Colorado, United States"
    assert (places[0].lat, places[0].lon) == (39.74, -104.98)


@responses.activate
def test_server_errors_become_external_service_errors():
    responses.get("https://geo.test/api/", json={}, status=503)

    with pytest.raises(ExternalServiceError):
        PhotonClient("https://geo.test", build_session()).search("Denver")


@responses.activate
def test_connection_failures_do_not_leak_request_details():
    responses.get("https://geo.test/api/", body=requests.ConnectionError("reset by peer"))

    with pytest.raises(ExternalServiceError) as error:
        PhotonClient("https://geo.test", build_session()).search("Denver")

    assert str(error.value) == "Geocoding service is unavailable: the request could not be completed"


@responses.activate
def test_rate_limits_fail_fast_without_honouring_retry_after():
    responses.get("https://geo.test/api/", json={}, status=429, headers={"Retry-After": "3600"})

    started = time.monotonic()
    with pytest.raises(ExternalServiceError, match="rate limit"):
        PhotonClient("https://geo.test", build_session()).search("Denver")

    assert time.monotonic() - started < 2
    assert len(responses.calls) == 1
