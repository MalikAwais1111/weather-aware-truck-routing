import pytest

from trips.domain.risk import (
    RiskLevel,
    WeatherSample,
    assess,
    classify_rain,
    classify_snow,
    classify_wind,
    classify_wind_for_load,
)


@pytest.mark.parametrize(
    ("wind", "expected"),
    [
        (0, RiskLevel.LOW),
        (24.9, RiskLevel.LOW),
        (25, RiskLevel.MODERATE),
        (34.9, RiskLevel.MODERATE),
        (35, RiskLevel.HIGH),
        (44.9, RiskLevel.HIGH),
        (45, RiskLevel.SEVERE),
        (54.9, RiskLevel.SEVERE),
        (55, RiskLevel.NO_TRAVEL),
        (80, RiskLevel.NO_TRAVEL),
    ],
)
def test_wind_thresholds(wind, expected):
    assert classify_wind(wind) == expected


@pytest.mark.parametrize(
    ("rain", "expected"),
    [
        (0.0, RiskLevel.LOW),
        (0.09, RiskLevel.LOW),
        (0.10, RiskLevel.MODERATE),
        (0.25, RiskLevel.HIGH),
        (0.50, RiskLevel.SEVERE),
        (1.00, RiskLevel.SEVERE),
        (1.01, RiskLevel.NO_TRAVEL),
    ],
)
def test_rain_thresholds(rain, expected):
    assert classify_rain(rain) == expected


@pytest.mark.parametrize(
    ("snow", "expected"),
    [
        (0.0, RiskLevel.LOW),
        (0.49, RiskLevel.LOW),
        (0.5, RiskLevel.MODERATE),
        (1.0, RiskLevel.HIGH),
        (2.0, RiskLevel.SEVERE),
        (3.0, RiskLevel.SEVERE),
        (3.1, RiskLevel.NO_TRAVEL),
    ],
)
def test_snow_thresholds(snow, expected):
    assert classify_snow(snow) == expected


@pytest.mark.parametrize(
    ("wind", "load", "expected"),
    [
        (60, 1_000, RiskLevel.NO_TRAVEL),
        (50, 30_000, RiskLevel.SEVERE),
        (50, 30_001, RiskLevel.NO_TRAVEL),
        (40, 40_000, RiskLevel.HIGH),
        (40, 40_001, RiskLevel.SEVERE),
        (30, 80_000, RiskLevel.MODERATE),
    ],
)
def test_load_rules(wind, load, expected):
    assert classify_wind_for_load(wind, load) == expected


def test_assess_takes_the_worst_condition():
    result = assess(WeatherSample(wind_mph=10, rain_in_per_hr=0.3, snow_in_per_hr=1.2), load_lbs=10_000)

    assert result.level == RiskLevel.HIGH
    assert result.reasons == ["Rain 0.30 in/hr", "Snow 1.20 in/hr"]


def test_assess_explains_load_driven_escalation():
    result = assess(WeatherSample(wind_mph=47, rain_in_per_hr=0, snow_in_per_hr=0), load_lbs=35_000)

    assert result.level == RiskLevel.NO_TRAVEL
    assert result.reasons == ["Wind 47 mph with a 35,000 lb load"]


def test_assess_low_risk_has_no_reasons():
    result = assess(WeatherSample(wind_mph=5, rain_in_per_hr=0, snow_in_per_hr=0), load_lbs=80_000)

    assert result.level == RiskLevel.LOW
    assert result.reasons == []
