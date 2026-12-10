from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView

from trips.clients.http import build_session
from trips.clients.photon import PhotonClient
from trips.services.trip_planner import build_trip_planner

from .presenters import present_places, present_trip_plan
from .serializers import PlaceSearchSerializer, TripPlanRequestSerializer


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


class TripPlanView(APIView):
    throttle_scope = "trip_plan"

    def post(self, request):
        serializer = TripPlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = build_trip_planner().plan(serializer.to_trip_request())
        data = serializer.validated_data
        return Response(present_trip_plan(plan, data["origin"], data["destination"]))
