from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from trips.exceptions import ExternalServiceError, RouteNotFoundError

STATUS_BY_ERROR = {
    RouteNotFoundError: status.HTTP_422_UNPROCESSABLE_ENTITY,
    ExternalServiceError: status.HTTP_502_BAD_GATEWAY,
}


def exception_handler(exc, context):
    for error_type, status_code in STATUS_BY_ERROR.items():
        if isinstance(exc, error_type):
            return Response({"detail": str(exc)}, status=status_code)
    return drf_exception_handler(exc, context)
