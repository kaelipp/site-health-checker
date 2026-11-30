from urllib.parse import urlparse

from .fetch import fetch
from .html_checks import (check_headings, check_img_alt, check_link_text,
                          check_meta_description, check_title, check_viewport_zoom)
from .models import Finding
from .net_checks import check_links, check_mixed_content, check_security_headers, check_tls_expiry

MAX_PAGES_LIMIT = 10


def run_audit(urls: list[str], *, min_interval: float = 1.0, max_pages: int = 5) -> list[Finding]:
    findings: list[Finding] = []
    tls_done: set[str] = set()
    for url in urls[:max_pages]:
        page = fetch(url, min_interval=min_interval)
        if page.error or page.status is None:
            findings.append(Finding("page-unreachable", "high", url, f"Page could not be loaded: {page.error}"))
            continue
        if page.status >= 400:
            findings.append(Finding("page-status", "high", url, f"Page returns HTTP {page.status}."))
            continue
        findings += check_security_headers(page.headers, url)
        parsed = urlparse(page.final_url)
        if parsed.scheme == "https" and parsed.hostname not in tls_done:
            tls_done.add(parsed.hostname)
            findings += check_tls_expiry(parsed.hostname, port=parsed.port or 443)
        if page.text:
            for check in (check_title, check_meta_description, check_img_alt, check_headings,
                          check_viewport_zoom, check_link_text, check_mixed_content):
                findings += check(page.text, page.final_url)
            findings += check_links(page.final_url, page.text, min_interval=min_interval)
    return findings
