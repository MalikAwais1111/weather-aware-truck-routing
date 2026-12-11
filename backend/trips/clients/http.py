import logging

import requests
from django.conf import settings
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from trips.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


def build_session() -> requests.Session:
    """Session with short retries for transient failures.

    Rate-limit responses (429) are not retried, and ``Retry-After`` is ignored: a free upstream
    API can ask clients to wait for minutes, and a user request must fail fast instead of hanging.
    """
    retry = Retry(
        total=2,
        backoff_factor=0.5,
        status_forcelist=(500, 502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=False,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=16))
    session.mount("http://", HTTPAdapter(max_retries=retry, pool_maxsize=16))
    session.headers["User-Agent"] = settings.TRUCK_ROUTING["HTTP_USER_AGENT"]
    return session


def get_json(session: requests.Session, service: str, url: str, params: dict) -> dict | list:
    try:
        response = session.get(url, params=params, timeout=settings.TRUCK_ROUTING["HTTP_TIMEOUT_SECONDS"])
    except requests.RequestException as error:
        logger.warning("%s request failed: %s", service, error)
        raise ExternalServiceError(service, "the request could not be completed") from error

    try:
        payload = response.json()
    except ValueError as error:
        raise ExternalServiceError(service, f"unexpected response (HTTP {response.status_code})") from error

    if response.status_code == 429:
        logger.warning("%s rate limit reached (HTTP 429)", service)
        raise ExternalServiceError(service, "its rate limit was reached, please try again in a minute")
    if response.status_code >= 500:
        logger.warning("%s returned HTTP %s", service, response.status_code)
        raise ExternalServiceError(service, f"HTTP {response.status_code}")
    return payload
