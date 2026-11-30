import pytest

from shc.html_checks import (
    check_headings,
    check_img_alt,
    check_link_text,
    check_meta_description,
    check_title,
    check_viewport_zoom,
)

URL = "https://example.test/"


def wrap(body="", head=""):
    return f"<html><head>{head}</head><body>{body}</body></html>"


def checks_of(findings):
    return [f.check for f in findings]


def test_check_title_flags_missing_title():
    assert checks_of(check_title(wrap(), URL)) == ["title"]


def test_check_title_flags_generic_short_title():
    findings = check_title(wrap(head="<title>Shop</title>"), URL)
    assert checks_of(findings) == ["title"]
    assert findings[0].severity == "low"


def test_check_title_accepts_descriptive_title():
    html = wrap(head="<title>Niima Studios | Streetwear shorts, tees and bags</title>")
    assert check_title(html, URL) == []


def test_check_meta_description_flags_missing():
    assert checks_of(check_meta_description(wrap(), URL)) == ["meta-description"]


def test_check_meta_description_accepts_present():
    html = wrap(head='<meta name="description" content="Explore our clothing collection and brands.">')
    assert check_meta_description(html, URL) == []


def test_check_img_alt_flags_missing_and_empty_alt_on_content_image():
    html = wrap('<img src="a.jpg"><img src="b.jpg" alt=""><img src="c.jpg" alt="Black tee">')
    assert checks_of(check_img_alt(html, URL)) == ["img-alt", "img-alt"]


def test_check_img_alt_allows_empty_alt_when_marked_decorative():
    html = wrap('<img src="a.jpg" alt="" role="presentation">')
    assert check_img_alt(html, URL) == []


def test_check_headings_flags_two_h1():
    findings = check_headings(wrap("<h1>A</h1><h1>B</h1>"), URL)
    assert "multiple-h1" in checks_of(findings)


def test_check_headings_flags_no_h1():
    findings = check_headings(wrap("<h2>A</h2>"), URL)
    assert "missing-h1" in checks_of(findings)


def test_check_headings_flags_skipped_level_and_h6_first():
    findings = check_headings(wrap("<h6>x</h6><h1>A</h1><h5>y</h5>"), URL)
    assert "heading-order" in checks_of(findings)


def test_check_headings_accepts_clean_outline():
    assert check_headings(wrap("<h1>A</h1><h2>B</h2><h3>C</h3><h2>D</h2>"), URL) == []


def test_check_viewport_zoom_flags_user_scalable_no():
    html = wrap(head='<meta name="viewport" content="width=device-width, user-scalable=no">')
    assert checks_of(check_viewport_zoom(html, URL)) == ["viewport-zoom"]


def test_check_viewport_zoom_flags_maximum_scale_1():
    html = wrap(head='<meta name="viewport" content="width=device-width, maximum-scale=1">')
    assert checks_of(check_viewport_zoom(html, URL)) == ["viewport-zoom"]


def test_check_viewport_zoom_accepts_normal_viewport():
    html = wrap(head='<meta name="viewport" content="width=device-width, initial-scale=1">')
    assert check_viewport_zoom(html, URL) == []


def test_check_link_text_flags_empty_and_slash_only_links():
    html = wrap('<a href="/a"></a><a href="/b">/</a><a href="/c">Shorts</a>')
    assert checks_of(check_link_text(html, URL)) == ["link-text", "link-text"]


def test_check_link_text_accepts_aria_label_and_image_alt():
    html = wrap('<a href="/a" aria-label="Cart"></a><a href="/b"><img src="x" alt="Home"></a>')
    assert check_link_text(html, URL) == []


@pytest.mark.parametrize(
    "fn",
    [check_title, check_meta_description, check_img_alt, check_headings, check_viewport_zoom, check_link_text],
)
@pytest.mark.parametrize("html", ["", "<<<not html at all", "\x00\x01"])
def test_every_check_survives_empty_or_malformed_input(fn, html):
    result = fn(html, URL)
    assert isinstance(result, list)
    assert len(result) <= 1


def test_heading_order_message_reads_naturally_when_page_starts_below_h1():
    findings = check_headings("<html><body><h3>Welcome</h3></body></html>", "http://x/")
    messages = [f.detail for f in findings if f.check == "heading-order"]
    assert messages == ["First heading on the page is H3; the page should start with H1."]
