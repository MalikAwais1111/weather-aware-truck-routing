"""Weather risk classification for a single checkpoint, following the assessment's risk and load rules."""

from dataclasses import dataclass, field
from enum import IntEnum


class RiskLevel(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def key(self) -> str:
        return self.name.lower()

    @property
    def label(self) -> str:
        return self.name.replace("_", " ").title()


@dataclass(frozen=True)
class WeatherSample:
    wind_mph: float
    rain_in_per_hr: float
    snow_in_per_hr: float


@dataclass(frozen=True)
class RiskAssessment:
    level: RiskLevel
    reasons: list[str] = field(default_factory=list)


HEAVY_LOAD_NO_TRAVEL_LBS = 30_000
HEAVY_LOAD_SEVERE_LBS = 40_000


def classify_wind(wind_mph: float) -> RiskLevel:
    if wind_mph >= 55:
        return RiskLevel.NO_TRAVEL
    if wind_mph >= 45:
        return RiskLevel.SEVERE
    if wind_mph >= 35:
        return RiskLevel.HIGH
    if wind_mph >= 25:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def classify_rain(rain_in_per_hr: float) -> RiskLevel:
    if rain_in_per_hr > 1.0:
        return RiskLevel.NO_TRAVEL
    if rain_in_per_hr >= 0.5:
        return RiskLevel.SEVERE
    if rain_in_per_hr >= 0.25:
        return RiskLevel.HIGH
    if rain_in_per_hr >= 0.1:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def classify_snow(snow_in_per_hr: float) -> RiskLevel:
    if snow_in_per_hr > 3.0:
        return RiskLevel.NO_TRAVEL
    if snow_in_per_hr >= 2.0:
        return RiskLevel.SEVERE
    if snow_in_per_hr >= 1.0:
        return RiskLevel.HIGH
    if snow_in_per_hr >= 0.5:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def classify_wind_for_load(wind_mph: float, load_lbs: float) -> RiskLevel:
    """Wind level after applying the load rules: strong crosswinds are worse for heavy trucks."""
    level = classify_wind(wind_mph)
    if level == RiskLevel.SEVERE and load_lbs > HEAVY_LOAD_NO_TRAVEL_LBS:
        return RiskLevel.NO_TRAVEL
    if level == RiskLevel.HIGH and load_lbs > HEAVY_LOAD_SEVERE_LBS:
        return RiskLevel.SEVERE
    return level


def assess(weather: WeatherSample, load_lbs: float) -> RiskAssessment:
    """The checkpoint takes the worst level across wind, rain and snow."""
    factors = [
        (classify_wind_for_load(weather.wind_mph, load_lbs), _wind_reason(weather.wind_mph, load_lbs)),
        (classify_rain(weather.rain_in_per_hr), f"Rain {weather.rain_in_per_hr:.2f} in/hr"),
        (classify_snow(weather.snow_in_per_hr), f"Snow {weather.snow_in_per_hr:.2f} in/hr"),
    ]
    level = max(factor_level for factor_level, _ in factors)
    if level == RiskLevel.LOW:
        return RiskAssessment(level=level)
    reasons = [reason for factor_level, reason in factors if factor_level == level]
    return RiskAssessment(level=level, reasons=reasons)


def _wind_reason(wind_mph: float, load_lbs: float) -> str:
    base = classify_wind(wind_mph)
    adjusted = classify_wind_for_load(wind_mph, load_lbs)
    if adjusted != base:
        return f"Wind {wind_mph:.0f} mph with a {load_lbs:,.0f} lb load"
    return f"Wind {wind_mph:.0f} mph"
