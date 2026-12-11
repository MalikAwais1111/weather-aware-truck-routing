from datetime import timedelta

from django.core.cache.backends.locmem import LocMemCache

from trips.services.weather_service import WeatherService, snap

from .factories import START, constant_forecast


class FakeWeatherClient:
    def __init__(self):
        self.requests = []

    def hourly(self, coordinates, start, end):
        self.requests.append(list(coordinates))
        return [constant_forecast(wind=coordinate[0]) for coordinate in coordinates]


def make_service(client):
    cache = LocMemCache("weather-service-tests", {})
    cache.clear()
    return WeatherService(client, cache_seconds=60, cache=cache)


def test_snap_rounds_to_the_lattice():
    assert snap((40.023, -99.976)) == (40.0, -100.0)
    assert snap((40.03, -99.97)) == (40.05, -99.95)


def test_nearby_points_share_one_lookup_and_order_is_preserved():
    client = FakeWeatherClient()
    service = make_service(client)

    forecasts = service.forecasts_for(
        [(40.01, -100.0), (41.0, -100.0), (40.0, -100.01)], START, START + timedelta(hours=3)
    )

    assert client.requests == [[(40.0, -100.0), (41.0, -100.0)]]
    assert [f.wind_mph[0] for f in forecasts] == [40.0, 41.0, 40.0]


def test_cached_points_are_not_fetched_again():
    client = FakeWeatherClient()
    service = make_service(client)
    end = START + timedelta(hours=3)

    service.forecasts_for([(40.0, -100.0)], START, end)
    service.forecasts_for([(40.0, -100.0), (42.0, -100.0)], START, end)

    assert client.requests == [[(40.0, -100.0)], [(42.0, -100.0)]]


def test_large_requests_are_split_into_batches():
    client = FakeWeatherClient()
    points = [(30 + i * 0.1, -100.0) for i in range(250)]

    make_service(client).forecasts_for(points, START, START + timedelta(hours=3))

    assert sorted(len(batch) for batch in client.requests) == [50, 50, 50, 50, 50]
