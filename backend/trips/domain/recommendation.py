"""Turns checkpoint risk into per-route mileage totals and picks the recommended route.

Routes are ranked lexicographically, as the assessment asks:
fewest Severe miles, then fewest High miles, then lowest average risk, then shortest travel time.
No Travel is stricter than Severe, so No Travel miles are compared before anything else.
"""

from dataclasses import dataclass
from itertools import pairwise

from .risk import RiskLevel


@dataclass(frozen=True)
class ScoredCheckpoint:
    mile: float
    level: RiskLevel | None


@dataclass(frozen=True)
class RiskSegment:
    start_index: int
    end_index: int
    start_mile: float
    end_mile: float
    level: RiskLevel | None

    @property
    def miles(self) -> float:
        return self.end_mile - self.start_mile


@dataclass(frozen=True)
class RouteRiskSummary:
    miles_by_level: dict[RiskLevel, float]
    unknown_miles: float
    average_risk: float | None
    max_level: RiskLevel | None

    def miles_at(self, level: RiskLevel) -> float:
        return self.miles_by_level.get(level, 0.0)


@dataclass(frozen=True)
class RouteCandidate:
    route_id: str
    label: str
    duration_seconds: float
    summary: RouteRiskSummary


def risk_segments(checkpoints: list[ScoredCheckpoint]) -> list[RiskSegment]:
    """Stretches between consecutive checkpoints.

    A stretch takes the worse of its two end checkpoints: conditions change between samples,
    and for a safety decision it is better to over-count bad miles than to miss them.
    """
    segments = []
    for index, (start, end) in enumerate(pairwise(checkpoints)):
        known = [level for level in (start.level, end.level) if level is not None]
        segments.append(
            RiskSegment(
                start_index=index,
                end_index=index + 1,
                start_mile=start.mile,
                end_mile=end.mile,
                level=max(known) if known else None,
            )
        )
    return segments


def summarize(segments: list[RiskSegment]) -> RouteRiskSummary:
    miles_by_level = {level: 0.0 for level in RiskLevel}
    unknown_miles = 0.0
    weighted_risk = 0.0
    known_miles = 0.0
    for segment in segments:
        if segment.level is None:
            unknown_miles += segment.miles
            continue
        miles_by_level[segment.level] += segment.miles
        weighted_risk += int(segment.level) * segment.miles
        known_miles += segment.miles

    levels = [segment.level for segment in segments if segment.level is not None]
    return RouteRiskSummary(
        miles_by_level=miles_by_level,
        unknown_miles=unknown_miles,
        average_risk=weighted_risk / known_miles if known_miles else None,
        max_level=max(levels) if levels else None,
    )


def ranking_key(candidate: RouteCandidate) -> tuple[float, ...]:
    summary = candidate.summary
    average = summary.average_risk if summary.average_risk is not None else float("inf")
    return (
        round(summary.miles_at(RiskLevel.NO_TRAVEL), 1),
        round(summary.miles_at(RiskLevel.SEVERE), 1),
        round(summary.miles_at(RiskLevel.HIGH), 1),
        round(average, 2),
        candidate.duration_seconds,
    )


def rank_routes(candidates: list[RouteCandidate]) -> list[RouteCandidate]:
    return sorted(candidates, key=ranking_key)


_CRITERIA = (
    ("fewest No Travel miles", lambda value: f"{value:.1f} mi"),
    ("fewest Severe miles", lambda value: f"{value:.1f} mi"),
    ("fewest High miles", lambda value: f"{value:.1f} mi"),
    ("lowest average risk", lambda value: f"{value:.2f}"),
    ("shortest travel time", lambda value: _format_duration(value)),
)


def explain_recommendation(ranked: list[RouteCandidate]) -> str:
    if not ranked:
        return "No routes were found."
    best = ranked[0]
    if len(ranked) == 1:
        return f"{best.label} is the only route available."

    best_key = ranking_key(best)
    runner_up = next((candidate for candidate in ranked[1:] if ranking_key(candidate) != best_key), None)
    if runner_up is None:
        return f"{best.label} is equivalent to the other options on risk and travel time."

    criterion, formatter, best_value, other_value = next(
        (criterion, formatter, best_value, other_value)
        for (criterion, formatter), best_value, other_value in zip(_CRITERIA, best_key, ranking_key(runner_up))
        if best_value != other_value
    )
    return (
        f"{best.label} has the {criterion}: {formatter(best_value)} vs {formatter(other_value)} on {runner_up.label}."
    )


def _format_duration(seconds: float) -> str:
    minutes = round(seconds / 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes:02d}m"
