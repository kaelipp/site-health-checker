"""Polite, bounded HTTP fetching: rate limited, max 5 redirect hops, never raises."""

import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import requests

MAX_HOPS = 5
_last_request: dict[str, float] = {}


@dataclass
class FetchResult:
    status: int | None
    final_url: str
    headers: dict = field(default_factory=dict)
    text: str = ""
    error: str | None = None
    hops: int = 0
    content_type: str = ""


def _wait(host: str, min_interval: float) -> None:
    if min_interval > 0:
        gap = time.monotonic() - _last_request.get(host, 0.0)
        if gap < min_interval:
            time.sleep(min_interval - gap)
    _last_request[host] = time.monotonic()


def fetch(url: str, *, timeout: float = 10, min_interval: float = 1.0) -> FetchResult:
    current = url
    hops = 0
    headers = {"User-Agent": "site-health-checker/0.1 (read-only, polite)"}
    while True:
        _wait(urlparse(current).netloc, min_interval)
        try:
            resp = requests.get(current, timeout=timeout, allow_redirects=False, headers=headers)
        except requests.RequestException as exc:
            return FetchResult(None, current, error=f"{type(exc).__name__}: {exc}"[:200], hops=hops)
        if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("Location"):
            hops += 1
            if hops > MAX_HOPS:
                return FetchResult(resp.status_code, current, dict(resp.headers), error="too many redirects", hops=MAX_HOPS)
            current = urljoin(current, resp.headers["Location"])
            continue
        ctype = resp.headers.get("Content-Type", "")
        text = resp.text if "html" in ctype.lower() or "text" in ctype.lower() else ""
        return FetchResult(resp.status_code, current, dict(resp.headers), text, None, hops, ctype)
