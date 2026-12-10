class TripPlanningError(Exception):
    """Base class for errors that should be reported to the API caller."""


class ExternalServiceError(TripPlanningError):
    def __init__(self, service: str, detail: str):
        super().__init__(f"{service} is unavailable: {detail}")
        self.service = service


class RouteNotFoundError(TripPlanningError):
    pass
