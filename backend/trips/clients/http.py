import logging

import requests
from django.conf import settings
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from trips.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


def build_session() -> requests.Session:
    retry = Retry(
        total=2,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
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

    if response.status_code >= 500 or response.status_code == 429:
        raise ExternalServiceError(service, f"HTTP {response.status_code}")
    return payload
