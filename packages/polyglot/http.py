"""HTTP helpers with retries and backoff for external scholarly APIs."""

from __future__ import annotations

import time
from typing import Any

import requests

DEFAULT_TIMEOUT = 12
RETRY_STATUSES = {429, 500, 502, 503, 504}


class ExternalAPIError(RuntimeError):
    def __init__(self, source: str, message: str, status: int | None = None):
        self.source = source
        self.status = status
        super().__init__(f"{source}: {message}")


def request_json(
    method: str,
    url: str,
    *,
    source: str,
    headers: dict[str, str] | None = None,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = 2,
) -> Any:
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            response = requests.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json_body,
                timeout=timeout,
            )
            if response.status_code in RETRY_STATUSES:
                wait = 2 if response.status_code == 429 else min(4, 1.5 ** attempt)
                time.sleep(wait)
                last_error = ExternalAPIError(source, response.text[:300], response.status_code)
                continue
            if response.status_code >= 400:
                raise ExternalAPIError(source, response.text[:400], response.status_code)
            if "application/json" in response.headers.get("Content-Type", "") or response.text[:1] in "{[":
                return response.json()
            return response.text
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            time.sleep(min(8, 1.5 ** attempt))
    raise ExternalAPIError(source, str(last_error) if last_error else "request failed")


def download_bytes(url: str, *, source: str, timeout: int = 60, retries: int = 3) -> bytes:
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            response = requests.get(url, timeout=timeout)
            if response.status_code in RETRY_STATUSES:
                time.sleep(min(8, 1.5 ** attempt))
                continue
            if response.status_code >= 400:
                raise ExternalAPIError(source, f"HTTP {response.status_code}", response.status_code)
            return response.content
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(min(8, 1.5 ** attempt))
    raise ExternalAPIError(source, str(last_error) if last_error else "download failed")
