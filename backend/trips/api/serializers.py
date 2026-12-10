from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from trips.domain.geo import haversine_miles
from trips.services.trip_planner import TripRequest

SAMPLE_INTERVAL_CHOICES = (10, 25, 50)
MAX_DEPARTURE_DAYS_AHEAD = 7
DEPARTURE_GRACE_PERIOD = timedelta(hours=1)
MAX_LOAD_LBS = 200_000


class PlaceSearchSerializer(serializers.Serializer):
    q = serializers.CharField(min_length=3, max_length=200, trim_whitespace=True)


class LocationSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=300)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)


class TripPlanRequestSerializer(serializers.Serializer):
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
