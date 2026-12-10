import re

from shc.models import Finding
from shc.report import to_html

SAMPLE = [
    Finding("broken-link", "high", "https://x.test/about", "Link to /team returns HTTP 404."),
    Finding("tls-expiry", "high", "https://x.test/", "Certificate expires in 9 days."),
    Finding("meta-description", "medium", "https://x.test/contact", "No meta description found."),
    Finding("viewport-zoom", "low", "https://x.test/", "Viewport disables user scaling."),
]


def render(findings=SAMPLE):
    return to_html(findings, site="x.test", pages=3, generated_at="2026-12-10")


def test_summary_counts_and_labels():
    html = render()
    assert re.search(r'class="stat high">\s*<b>2</b>', html)
    assert re.search(r'class="stat medium">\s*<b>1</b>', html)
    assert re.search(r'class="stat low">\s*<b>1</b>', html)
    for text in ("x.test", "3 pages", "2026-12-10"):
        assert text in html


def test_findings_grouped_in_priority_order():
    html = render()
    assert html.index("High priority") < html.index("Medium priority") < html.index("Low priority")
    only_low = render([SAMPLE[3]])
    assert "High priority" not in only_low and "Medium priority" not in only_low


def test_finding_text_is_escaped():
    nasty = [Finding("alt-text", "medium", "https://x.test/?a=1&b=<2>", "<script>alert(1)</script> & more")]
    html = render(nasty)
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; more" in html
    assert html.count("<script") == render([]).count("<script")
    assert "?a=1&amp;b=&lt;2&gt;" in html


def test_zero_findings_renders_message():
    html = render([])
    assert "No opportunities found" in html
    for sev in ("high", "medium", "low"):
        assert re.search(rf'class="stat {sev}">\s*<b>0</b>', html)


def test_severity_has_symbol_and_label():
    html = render()
    assert "▲ High priority" in html
    assert "■ Medium priority" in html
    assert "● Low priority" in html


def _part(html, tag):
    m = re.search(rf"<{tag}>(.*?)</{tag}>", html, re.S)
    return m.group(1) if m else ""


def test_page_is_self_contained():
    html = render()
    for banned in ("<link", "@import", " src=", 'href="http'):
        assert banned not in html


def test_long_unbroken_text_wraps():
    assert "overflow-wrap" in _part(render(), "style")


def test_print_rules_present():
    css = _part(render(), "style")
    assert "@media print" in css
    print_block = css[css.index("@media print"):]
    assert re.search(r"#controls\s*\{[^}]*display:\s*none", print_block)


def test_findings_visible_without_script():
    html = re.sub(r"<script>.*?</script>", "", render(), flags=re.S)
    for f in SAMPLE:
        assert f.check in html
    assert re.search(r'<nav id="controls" hidden>', html)


def test_red_only_for_high():
    css = _part(render(), "style")
    assert len(re.findall(r"#[0-9a-fA-F]{6}\b", css.split("@media print")[0])) >= 1
    reds = re.findall(r"--high\s*:\s*(#[0-9a-fA-F]{6})", css)
    assert len(reds) == 1 and css.count(reds[0]) == 1
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if "var(--high)" in body:
            assert "high" in selector


def test_script_uses_text_only():
    js = _part(render(), "script")
    assert js and "innerHTML" not in js and "eval(" not in js
