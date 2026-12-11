import math
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from trips.domain.forecast import ForecastLookup, HourlyForecast
from trips.domain.geo import haversine_miles
from trips.services.trip_planner import TripRequest

SAMPLE_INTERVAL_CHOICES = (10, 25, 50)
MAX_DEPARTURE_DAYS_AHEAD = 7
DEPARTURE_GRACE_PERIOD = timedelta(hours=1)
MAX_LOAD_LBS = 200_000
MAX_FORECAST_POINTS = 3000
MAX_FORECAST_HOURS = 400


class PlaceSearchSerializer(serializers.Serializer):
    q = serializers.CharField(min_length=3, max_length=200, trim_whitespace=True)


class LocationSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=300)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)


class TripRequestSerializer(serializers.Serializer):
    origin = LocationSerializer()
    destination = LocationSerializer()
    departure_time = serializers.DateTimeField()
    load_weight_lbs = serializers.FloatField(min_value=0, max_value=MAX_LOAD_LBS)
    sample_interval_miles = serializers.ChoiceField(choices=SAMPLE_INTERVAL_CHOICES, default=25)

    def validate_departure_time(self, value):
        now = timezone.now()
        if value < now - DEPARTURE_GRACE_PERIOD:
            raise serializers.ValidationError("Departure time cannot be in the past.")
        if value > now + timedelta(days=MAX_DEPARTURE_DAYS_AHEAD):
            raise serializers.ValidationError(
                f"Departure must be within the next {MAX_DEPARTURE_DAYS_AHEAD} days "
                "so the whole trip stays inside the forecast range."
            )
        return value

    def validate(self, attrs):
        origin = (attrs["origin"]["lat"], attrs["origin"]["lon"])
        destination = (attrs["destination"]["lat"], attrs["destination"]["lon"])
        if haversine_miles(origin, destination) < 1:
            raise serializers.ValidationError({"destination": "Destination must be different from the origin."})
        return attrs

    def to_trip_request(self) -> TripRequest:
        data = self.validated_data
        return TripRequest(
            origin=(data["origin"]["lat"], data["origin"]["lon"]),
            destination=(data["destination"]["lat"], data["destination"]["lon"]),
            departure=data["departure_time"],
            load_lbs=data["load_weight_lbs"],
            interval_miles=data["sample_interval_miles"],
        )


class HourlyValuesField(serializers.Field):
    """A list of hourly numbers, where ``null`` marks an hour the forecast does not cover.

    Validated in one pass instead of a ``FloatField`` per value: a long trip sends tens of
    thousands of values and per-value field objects would dominate the request time.
    """

    default_error_messages = {"invalid": "Expected a list of at most {max_hours} numbers or nulls."}

    def to_internal_value(self, data):
        if not isinstance(data, list) or len(data) > MAX_FORECAST_HOURS or not all(map(_is_number_or_null, data)):
            self.fail("invalid", max_hours=MAX_FORECAST_HOURS)
        return [None if value is None else float(value) for value in data]


class PointForecastSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    wind_mph = HourlyValuesField()
    rain_in_per_hr = HourlyValuesField()
    snow_in_per_hr = HourlyValuesField()

    def validate(self, attrs):
        if not len(attrs["wind_mph"]) == len(attrs["rain_in_per_hr"]) == len(attrs["snow_in_per_hr"]):
            raise serializers.ValidationError("Every hourly series must have the same length.")
        return attrs


class WeatherSerializer(serializers.Serializer):
    start_time = serializers.DateTimeField()
    points = PointForecastSerializer(many=True, max_length=MAX_FORECAST_POINTS)


class TripPlanRequestSerializer(TripRequestSerializer):
    weather = WeatherSerializer()

    def to_forecast_lookup(self) -> ForecastLookup:
        weather = self.validated_data["weather"]
        return ForecastLookup(
            {
                (point["lat"], point["lon"]): HourlyForecast(
                    start=weather["start_time"],
                    wind_mph=point["wind_mph"],
                    rain_in_per_hr=point["rain_in_per_hr"],
                    snow_in_per_hr=point["snow_in_per_hr"],
                )
                for point in weather["points"]
            }
        )


def _is_number_or_null(value) -> bool:
    if value is None:
        return True
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)
