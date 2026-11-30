"""Pure HTML checks: each takes (html, url) and returns a list of Finding."""

import re

from bs4 import BeautifulSoup

from .models import Finding


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html or "", "html.parser")


def check_title(html: str, url: str) -> list[Finding]:
    tag = _soup(html).find("title")
    text = tag.get_text(strip=True) if tag else ""
    if not text:
        return [Finding("title", "medium", url, "Page has no title; search results and browser tabs show nothing useful.")]
    if len(text.split()) < 3 and len(text) < 20:
        return [Finding("title", "low", url, f'Title "{text}" is very short; a descriptive title helps search and sharing.')]
    return []


def check_meta_description(html: str, url: str) -> list[Finding]:
    tag = _soup(html).find("meta", attrs={"name": re.compile("^description$", re.I)})
    if not tag or not (tag.get("content") or "").strip():
        return [Finding("meta-description", "low", url, "No meta description; search engines will pick their own snippet.")]
    return []


def check_img_alt(html: str, url: str) -> list[Finding]:
    findings = []
    for img in _soup(html).find_all("img"):
        decorative = img.get("role") in ("presentation", "none") or img.get("aria-hidden") == "true"
        alt = img.get("alt")
        if alt is None or (alt.strip() == "" and not decorative):
            src = img.get("src", "")[:80]
            findings.append(Finding("img-alt", "medium", url, f"Image without descriptive alt text: {src}"))
    return findings


def check_headings(html: str, url: str) -> list[Finding]:
    heads = _soup(html).find_all(re.compile(r"^h[1-6]$"))
    levels = [int(h.name[1]) for h in heads]
    findings = []
    h1_count = levels.count(1)
    if h1_count == 0:
        findings.append(Finding("missing-h1", "medium", url, "No H1 heading on the page."))
    elif h1_count > 1:
        findings.append(Finding("multiple-h1", "low", url, f"{h1_count} H1 headings; one per page is the convention."))
    if levels:
        previous = 0
        for level in levels:
            if previous == 0 and level > 2 or (previous and level - previous > 1):
                if previous == 0:
                    detail = f"First heading on the page is H{level}; the page should start with H1."
                else:
                    detail = f"Heading level jumps from H{previous} to H{level}."
                findings.append(Finding("heading-order", "low", url, detail))
                break
            previous = level
    return findings


def check_viewport_zoom(html: str, url: str) -> list[Finding]:
    tag = _soup(html).find("meta", attrs={"name": re.compile("^viewport$", re.I)})
    content = (tag.get("content") if tag else "") or ""
    normalized = content.replace(" ", "").lower()
    if "user-scalable=no" in normalized or re.search(r"maximum-scale=1(\.0)?(,|$)", normalized):
        return [Finding("viewport-zoom", "medium", url, "Viewport blocks pinch-zoom, which hurts users who need magnification.")]
    return []


def check_link_text(html: str, url: str) -> list[Finding]:
    findings = []
    for a in _soup(html).find_all("a", href=True):
        text = a.get_text(strip=True)
        has_label = bool((a.get("aria-label") or "").strip()) or bool((a.get("title") or "").strip())
        img_alt = any((i.get("alt") or "").strip() for i in a.find_all("img"))
        if (not text or text == "/") and not has_label and not img_alt:
            findings.append(Finding("link-text", "medium", url, f"Link to {a['href'][:80]} has no readable name."))
    return findings
