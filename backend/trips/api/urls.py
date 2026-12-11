from django.urls import path

from .views import HealthView, PlaceSearchView, TripPlanView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("places/", PlaceSearchView.as_view(), name="place-search"),
    path("trips/plan/", TripPlanView.as_view(), name="trip-plan"),
]
