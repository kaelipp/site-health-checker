"""Network-dependent checks. All return list[Finding] and never raise."""

import re
import socket
import ssl
from datetime import datetime, timezone
from urllib.parse import urljoin, urldefrag, urlparse

from bs4 import BeautifulSoup

from .fetch import fetch
from .models import Finding

SKIP_SCHEMES = ("mailto:", "tel:", "javascript:", "#", "data:", "sms:")


def check_links(page_url: str, html: str, *, same_site_only: bool = True,
                min_interval: float = 1.0, timeout: float = 10) -> list[Finding]:
    soup = BeautifulSoup(html or "", "html.parser")
    base_host = urlparse(page_url).netloc
    seen: set[str] = set()
    findings: list[Finding] = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.lower().startswith(SKIP_SCHEMES):
            continue
        target, _ = urldefrag(urljoin(page_url, href))
        parsed = urlparse(target)
        if parsed.scheme not in ("http", "https") or target in seen:
            continue
        if same_site_only and parsed.netloc != base_host:
            continue
        seen.add(target)
        r = fetch(target, timeout=timeout, min_interval=min_interval)
        if r.error and r.error == "too many redirects":
            findings.append(Finding("redirect-loop", "high", target, "Redirect chain exceeds 5 hops or loops."))
        elif r.error:
            findings.append(Finding("broken-link", "high", target, f"Unreachable: {r.error}"))
        elif r.status in (403, 429):
            findings.append(Finding("blocked-link", "low", target, f"Server answered {r.status}; link could not be verified (bot protection or rate limit)."))
        elif r.status is not None and r.status >= 400:
            findings.append(Finding("broken-link", "high", target, f"Link returns HTTP {r.status}."))
    return findings


_HEADERS = [
    ("strict-transport-security", "header-hsts", "Strict-Transport-Security is not set."),
    ("x-content-type-options", "header-nosniff", "X-Content-Type-Options is not set."),
    ("referrer-policy", "header-referrer", "Referrer-Policy is not set."),
    ("content-security-policy", "header-csp", "Content-Security-Policy is not set."),
]


def check_security_headers(headers: dict, url: str) -> list[Finding]:
    present = {k.lower() for k in (headers or {})}
    return [Finding(check, "low", url, detail) for header, check, detail in _HEADERS if header not in present]


def check_tls_expiry(host: str, *, port: int = 443, warn_days: int = 21, timeout: float = 5) -> list[Finding]:
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as tls:
                cert = tls.getpeercert()
        expires = datetime.fromtimestamp(ssl.cert_time_to_seconds(cert["notAfter"]), tz=timezone.utc)
    except Exception as exc:  # network, TLS, or parsing failure: report, never raise
        return [Finding("tls", "medium", f"{host}:{port}", f"Could not read certificate: {type(exc).__name__}")]
    days = (expires - datetime.now(timezone.utc)).days
    if days < 0:
        return [Finding("tls", "high", host, "Certificate has expired.")]
    if days <= warn_days:
        return [Finding("tls", "medium", host, f"Certificate expires in {days} days.")]
    return []


def check_mixed_content(html: str, url: str) -> list[Finding]:
    if urlparse(url).scheme != "https":
        return []
    soup = BeautifulSoup(html or "", "html.parser")
    bad = [t for t in soup.find_all(["img", "script", "link", "iframe", "source"])
           if re.match(r"^http://", (t.get("src") or t.get("href") or ""), re.I)]
    if bad:
        return [Finding("mixed-content", "medium", url, f"{len(bad)} resource(s) loaded over plain http on an https page.")]
    return []
