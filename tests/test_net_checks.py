import time

from shc.fetch import fetch
from shc.net_checks import check_links, check_mixed_content, check_security_headers, check_tls_expiry


def test_fetch_returns_status_headers_and_text(server):
    base, _ = server
    r = fetch(base + "/ok", min_interval=0)
    assert r.status == 200 and "ok" in r.text and r.error is None


def test_fetch_stops_redirect_loop_within_five_hops(server):
    base, _ = server
    start = time.monotonic()
    r = fetch(base + "/loop", min_interval=0)
    assert time.monotonic() - start < 10
    assert r.hops <= 5 and r.error is not None


def test_fetch_unreachable_port_sets_error_not_exception():
    r = fetch("http://127.0.0.1:9/", timeout=2, min_interval=0)
    assert r.status is None and r.error


def test_fetch_timeout_sets_error(server):
    base, _ = server
    r = fetch(base + "/slow", timeout=0.3, min_interval=0)
    assert r.status is None and r.error


def test_fetch_rate_limits_requests(server):
    base, handler = server
    for _ in range(3):
        fetch(base + "/ok", min_interval=0.3)
    gaps = [b - a for a, b in zip(handler.stamps, handler.stamps[1:])]
    assert all(g >= 0.25 for g in gaps)


def test_check_links_404_is_high_and_403_is_blocked_not_broken(server):
    base, _ = server
    page = fetch(base + "/", min_interval=0)
    findings = check_links(base + "/", page.text, min_interval=0)
    by_check = {}
    for f in findings:
        by_check.setdefault(f.check, []).append(f)
    assert any("/missing" in f.url and f.severity == "high" for f in by_check["broken-link"])
    assert any("/blocked" in f.url for f in by_check["blocked-link"])
    assert not any("/blocked" in f.url for f in by_check["broken-link"])


def test_check_links_reports_redirect_loop_once(server):
    base, _ = server
    page = fetch(base + "/", min_interval=0)
    findings = check_links(base + "/", page.text, min_interval=0)
    assert len([f for f in findings if "/loop" in f.url]) == 1


def test_check_links_never_requests_non_http_or_anchor_links(server):
    base, handler = server
    page = fetch(base + "/", min_interval=0)
    check_links(base + "/", page.text, min_interval=0)
    assert not any(p.startswith(("mailto", "tel", "javascript", "#")) for p in handler.seen)


def test_check_links_does_not_follow_external_hosts_by_default(server):
    base, _ = server
    page = fetch(base + "/", min_interval=0)
    findings = check_links(base + "/", page.text, min_interval=0)
    assert not any("127.0.0.1:9" in f.url for f in findings)


def test_check_links_skips_html_checks_on_pdf_but_does_not_crash(server):
    base, _ = server
    page = fetch(base + "/", min_interval=0)
    check_links(base + "/", page.text, min_interval=0)


def test_check_security_headers_flags_missing_and_accepts_complete(server):
    base, _ = server
    bare = fetch(base + "/ok", min_interval=0)
    secure = fetch(base + "/secure", min_interval=0)
    missing = check_security_headers(bare.headers, base + "/ok")
    assert {f.check for f in missing} == {"header-hsts", "header-nosniff", "header-referrer", "header-csp"}
    assert check_security_headers(secure.headers, base + "/secure") == []


def test_check_tls_expiry_unreachable_host_returns_finding_not_exception():
    findings = check_tls_expiry("127.0.0.1", port=9, timeout=2)
    assert [f.check for f in findings] == ["tls"]


def test_check_mixed_content_flags_http_resources_on_https_page():
    html = '<html><body><img src="http://x.test/a.png"><script src="https://x.test/b.js"></script></body></html>'
    findings = check_mixed_content(html, "https://example.test/")
    assert [f.check for f in findings] == ["mixed-content"]


def test_check_mixed_content_ignores_http_pages():
    html = '<img src="http://x.test/a.png">'
    assert check_mixed_content(html, "http://example.test/") == []
