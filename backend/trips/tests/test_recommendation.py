import pytest

from trips.domain.recommendation import (
    RouteCandidate,
    RouteRiskSummary,
    ScoredCheckpoint,
    explain_recommendation,
    rank_routes,
    risk_segments,
    summarize,
)
from trips.domain.risk import RiskLevel


def candidate(route_id, duration=3600, **miles):
    miles_by_level = {level: float(miles.get(level.key, 0)) for level in RiskLevel}
    total = sum(miles_by_level.values())
    summary = RouteRiskSummary(
        miles_by_level=miles_by_level,
        unknown_miles=0.0,
        average_risk=sum(int(level) * value for level, value in miles_by_level.items()) / total,
        max_level=max(level for level, value in miles_by_level.items() if value),
    )
    return RouteCandidate(route_id, f"Route {route_id}", duration, summary)


def test_segments_take_the_worse_endpoint():
    segments = risk_segments(
        [
            ScoredCheckpoint(0, RiskLevel.LOW),
            ScoredCheckpoint(10, RiskLevel.HIGH),
            ScoredCheckpoint(20, None),
            ScoredCheckpoint(30, None),
        ]
    )

    assert [s.level for s in segments] == [RiskLevel.HIGH, RiskLevel.HIGH, None]


def test_summary_totals_and_distance_weighted_average():
    segments = risk_segments(
        [
            ScoredCheckpoint(0, RiskLevel.LOW),
            ScoredCheckpoint(30, RiskLevel.LOW),
            ScoredCheckpoint(40, RiskLevel.SEVERE),
        ]
    )

    summary = summarize(segments)

    assert summary.miles_at(RiskLevel.LOW) == 30
    assert summary.miles_at(RiskLevel.SEVERE) == 10
    assert summary.average_risk == pytest.approx(3 * 10 / 40)
    assert summary.max_level == RiskLevel.SEVERE


def test_unknown_stretches_are_excluded_from_the_average():
    summary = summarize(risk_segments([ScoredCheckpoint(0, None), ScoredCheckpoint(10, None)]))

    assert summary.unknown_miles == 10
    assert summary.average_risk is None
    assert summary.max_level is None


def test_fewer_severe_miles_beats_a_faster_route():
    fast_but_severe = candidate("A", duration=3600, low=90, severe=10)
    slow_but_safe = candidate("B", duration=7200, low=80, high=30)

    assert rank_routes([fast_but_severe, slow_but_safe])[0].route_id == "B"


def test_no_travel_is_worse_than_any_amount_of_severe():
    blocked = candidate("A", low=99, no_travel=1)
    rough = candidate("B", severe=100)

    assert rank_routes([blocked, rough])[0].route_id == "B"


def test_high_miles_break_a_severe_tie():
    assert rank_routes([candidate("A", high=20, low=80), candidate("B", high=5, low=95)])[0].route_id == "B"


def test_average_risk_breaks_a_high_tie():
    assert rank_routes([candidate("A", moderate=50, low=50), candidate("B", moderate=10, low=90)])[0].route_id == "B"


def test_travel_time_breaks_a_full_risk_tie():
    assert rank_routes([candidate("A", 5000, low=100), candidate("B", 4000, low=100)])[0].route_id == "B"


def test_explanation_names_the_deciding_criterion():
    ranked = rank_routes([candidate("A", low=90, severe=10), candidate("B", low=100)])

    assert explain_recommendation(ranked) == "Route B has the fewest Severe miles: 0.0 mi vs 10.0 mi on Route A."


def test_explanation_for_travel_time():
    ranked = rank_routes([candidate("A", 7260, low=100), candidate("B", 3600, low=100)])

    assert explain_recommendation(ranked) == "Route B has the shortest travel time: 1h 00m vs 2h 01m on Route A."


def test_explanation_for_single_route():
    assert explain_recommendation([candidate("A", low=10)]) == "Route A is the only route available."


def test_explanation_skips_identical_runner_up():
    ranked = rank_routes([candidate("A", low=100), candidate("B", low=100), candidate("C", 9000, low=100)])

    assert explain_recommendation(ranked) == "Route A has the shortest travel time: 1h 00m vs 2h 30m on Route C."


def test_explanation_when_all_routes_are_equivalent():
    ranked = [candidate("A", low=100), candidate("B", low=100)]

    assert explain_recommendation(ranked) == "Route A is equivalent to the other options on risk and travel time."
