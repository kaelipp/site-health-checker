import json

import pytest

from shc.cli import main
from shc.models import Finding
from shc.report import to_json, to_markdown
from shc.audit import run_audit


def test_run_audit_finds_broken_link_and_security_headers(server):
    base, _ = server
    findings = run_audit([base + "/"], min_interval=0, max_pages=5)
    checks = {f.check for f in findings}
    assert "broken-link" in checks
    assert "header-hsts" in checks


def test_run_audit_caps_pages(server):
    base, handler = server
    run_audit([base + "/ok"] * 8, min_interval=0, max_pages=3)
    assert handler.seen.count("/ok") == 3


def test_run_audit_reports_unreachable_page_and_continues(server):
    base, _ = server
    findings = run_audit(["http://127.0.0.1:9/", base + "/ok"], min_interval=0, max_pages=5)
    assert any(f.check == "page-unreachable" for f in findings)
    assert any(f.check == "header-hsts" for f in findings)


SAMPLE = [
    Finding("broken-link", "high", "https://x.test/a", "Link returns HTTP 404."),
    Finding("title", "low", "https://x.test/", "Title is short."),
]


def test_to_markdown_groups_by_severity_and_uses_opportunity_framing():
    md = to_markdown(SAMPLE)
    assert "## High priority" in md and "## Low priority" in md
    assert "Medium priority" not in md
    assert "opportunit" in md.lower()
    assert "mistake" not in md.lower() and "error" not in md.lower()


def test_to_markdown_with_no_findings_says_so():
    assert "No opportunities found" in to_markdown([])


def test_to_json_round_trips():
    data = json.loads(to_json(SAMPLE))
    assert data[0]["check"] == "broken-link" and len(data) == 2


def test_cli_rejects_max_pages_above_ten(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["http://example.test/", "--max-pages", "11"])
    assert exc.value.code == 2


def test_cli_writes_report_file(server, tmp_path):
    base, _ = server
    out = tmp_path / "report.md"
    code = main([base + "/ok", "--out", str(out), "--min-interval", "0"])
    assert code == 0 and out.read_text().startswith("# Site health")
