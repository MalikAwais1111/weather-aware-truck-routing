from datetime import timedelta

from trips.domain.forecast import ForecastLookup, HourlyForecast, snap

from .factories import START


def make_forecast():
    return HourlyForecast(
        start=START,
        wind_mph=[10, 20, 30],
        rain_in_per_hr=[0.0, 0.2, 0.4],
        snow_in_per_hr=[0.0, 0.0, None],
    )


def test_wind_uses_the_nearest_hour_and_precipitation_the_hour_in_progress():
    sample = make_forecast().at(START + timedelta(minutes=20))

    assert sample.wind_mph == 10
    assert sample.rain_in_per_hr == 0.2


def test_on_the_hour_uses_that_hour():
    sample = make_forecast().at(START + timedelta(hours=1))

    assert (sample.wind_mph, sample.rain_in_per_hr) == (20, 0.2)


def test_outside_the_forecast_window_returns_none():
    forecast = make_forecast()

    assert forecast.at(START - timedelta(hours=1)) is None
    assert forecast.at(START + timedelta(hours=5)) is None


def test_missing_values_return_none():
    assert make_forecast().at(START + timedelta(hours=2)) is None


def test_snap_rounds_to_the_lattice():
    assert snap((40.023, -99.976)) == (40.0, -100.0)
    assert snap((40.03, -99.97)) == (40.05, -99.95)


def test_lookup_resolves_nearby_coordinates_to_the_same_lattice_point():
    forecast = make_forecast()
    lookup = ForecastLookup({(40.0, -100.0): forecast})

    assert lookup.get((40.01, -99.99)) is forecast
    assert lookup.get((41.0, -100.0)) is None
