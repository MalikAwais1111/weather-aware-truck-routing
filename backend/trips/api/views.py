from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView

from trips.clients.http import build_session
from trips.clients.photon import PhotonClient
from trips.services.trip_planner import build_trip_planner

from .presenters import present_forecast_request, present_places, present_trip_plan
from .serializers import PlaceSearchSerializer, TripPlanRequestSerializer, TripRequestSerializer


class HealthView(APIView):
    def get(self, request):
        return Response({"status": "ok"})


class PlaceSearchView(APIView):
    throttle_scope = "places"

    def get(self, request):
        serializer = PlaceSearchSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        client = PhotonClient(settings.TRUCK_ROUTING["PHOTON_BASE_URL"], build_session())
        return Response(present_places(client.search(serializer.validated_data["q"])))


class ForecastPointsView(APIView):
    throttle_scope = "forecast_points"

    def post(self, request):
        serializer = TripRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(present_forecast_request(build_trip_planner().forecast_request(serializer.to_trip_request())))


class TripPlanView(APIView):
    throttle_scope = "trip_plan"

    def post(self, request):
        serializer = TripPlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = build_trip_planner().plan(serializer.to_trip_request(), serializer.to_forecast_lookup())
        data = serializer.validated_data
        return Response(present_trip_plan(plan, data["origin"], data["destination"]))
