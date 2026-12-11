"""Converts planning results into the JSON shape the frontend consumes."""

from datetime import UTC, datetime

from trips.clients.photon import Place
from trips.domain.geo import Coordinate
from trips.domain.recommendation import RouteRiskSummary
from trips.domain.risk import RiskLevel
from trips.services.trip_planner import (
    ForecastRequest,
    Heatmap,
    PlannedCheckpoint,
    PlannedRoute,
    PlannedSegment,
    TripPlan,
)


def present_places(places: list[Place]) -> dict:
    return {"results": [{"label": place.label, "lat": place.lat, "lon": place.lon} for place in places]}


def present_forecast_request(forecast_request: ForecastRequest) -> dict:
    return {
        "start_time": _iso(forecast_request.start),
        "end_time": _iso(forecast_request.end),
        "points": [[lat, lon] for lat, lon in forecast_request.points],
    }


def present_trip_plan(plan: TripPlan, origin: dict, destination: dict) -> dict:
    request = plan.request
    return {
        "origin": origin,
        "destination": destination,
        "departure_time": _iso(request.departure),
        "load_weight_lbs": request.load_lbs,
        "sample_interval_miles": request.interval_miles,
        "recommended_route_id": plan.recommended_route_id,
        "recommendation_reason": plan.recommendation_reason,
        "advisory": plan.advisory,
        "routes": [_route(route) for route in plan.routes],
        "heatmap": _heatmap(plan.heatmap),
    }


def _route(route: PlannedRoute) -> dict:
    return {
        "id": route.id,
        "label": route.label,
        "rank": route.rank,
        "is_recommended": route.is_recommended,
        "distance_miles": round(route.distance_miles, 1),
        "duration_seconds": round(route.duration_seconds),
        "departure_time": _iso(route.departure),
        "arrival_time": _iso(route.arrival),
        "risk_summary": _summary(route.summary),
        "checkpoints": [_checkpoint(checkpoint) for checkpoint in route.checkpoints],
        "segments": [_segment(segment) for segment in route.segments],
    }


def _summary(summary: RouteRiskSummary) -> dict:
    return {
        "max_level": _level_key(summary.max_level),
        "average_risk": None if summary.average_risk is None else round(summary.average_risk, 2),
        "miles_by_level": {level.key: round(miles, 1) for level, miles in summary.miles_by_level.items()},
        "unknown_miles": round(summary.unknown_miles, 1),
    }


def _checkpoint(checkpoint: PlannedCheckpoint) -> dict:
    weather = checkpoint.weather
    assessment = checkpoint.assessment
    return {
        "mile": round(checkpoint.mile, 1),
        **_point(checkpoint.coordinate),
        "eta": _iso(checkpoint.eta),
        "weather": None
        if weather is None
        else {
            "wind_mph": round(weather.wind_mph, 1),
            "rain_in_per_hr": round(weather.rain_in_per_hr, 3),
            "snow_in_per_hr": round(weather.snow_in_per_hr, 3),
        },
        "risk_level": _level_key(assessment.level if assessment else None),
        "risk_score": int(assessment.level) if assessment else None,
        "risk_reasons": assessment.reasons if assessment else [],
    }


def _segment(segment: PlannedSegment) -> dict:
    return {
        "start_mile": round(segment.start_mile, 1),
        "end_mile": round(segment.end_mile, 1),
        "risk_level": _level_key(segment.level),
        "coordinates": [[round(lat, 5), round(lon, 5)] for lat, lon in segment.coordinates],
    }


def _heatmap(heatmap: Heatmap) -> dict:
    return {
        "start_time": _iso(heatmap.start),
        "hours": heatmap.hours,
        "cell_size": {"lat": round(heatmap.cell_size_lat, 5), "lon": round(heatmap.cell_size_lon, 5)},
        "cells": [
            {
                **_point(cell.coordinate),
                "risk": cell.risk,
                "wind_mph": _rounded(cell.wind_mph, 1),
                "rain_in_per_hr": _rounded(cell.rain_in_per_hr, 3),
                "snow_in_per_hr": _rounded(cell.snow_in_per_hr, 3),
            }
            for cell in heatmap.cells
        ],
    }


def _point(coordinate: Coordinate) -> dict:
    return {"lat": round(coordinate[0], 5), "lon": round(coordinate[1], 5)}


def _rounded(values: list[float | None], digits: int) -> list[float | None]:
    return [None if value is None else round(value, digits) for value in values]


def _level_key(level: RiskLevel | None) -> str | None:
    return None if level is None else level.key


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")
