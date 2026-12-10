import json
from dataclasses import asdict
from html import escape
from urllib.parse import urlparse

from .models import Finding
from .report_assets import SCRIPT, STYLE

_ORDER = [("high", "High priority"), ("medium", "Medium priority"), ("low", "Low priority")]


def to_json(findings: list[Finding]) -> str:
    return json.dumps([asdict(f) for f in findings], indent=2)


def to_markdown(findings: list[Finding]) -> str:
    lines = ["# Site health review", "",
             "Observations are listed as opportunities to improve, ordered by priority.", ""]
    if not findings:
        return "\n".join(lines + ["No opportunities found in the pages reviewed.", ""])
    for severity, heading in _ORDER:
        group = [f for f in findings if f.severity == severity]
        if not group:
            continue
        lines += [f"## {heading}", ""]
        lines += [f"- **{f.check}** — {f.url}: {f.detail}" for f in group]
        lines.append("")
    return "\n".join(lines)


_SYMBOLS = {"high": "\u25b2", "medium": "\u25a0", "low": "\u25cf"}
_LABELS = {"high": "High", "medium": "Medium", "low": "Low"}


def _display_path(url: str) -> str:
    parts = urlparse(url)
    if not parts.netloc:
        return url
    return (parts.path or "/") + (f"?{parts.query}" if parts.query else "")


def _row(f: Finding) -> str:
    return (
        f'<li class="finding"><span class="mark" aria-hidden="true">{_SYMBOLS[f.severity]}</span>'
        f"<div><strong>{escape(f.check)}</strong>"
        f"<p><code>{escape(_display_path(f.url))}</code> <span>{escape(f.detail)}</span></p></div></li>"
    )


def to_html(findings: list[Finding], *, site: str, pages: int, generated_at: str) -> str:
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in _SYMBOLS}
    bar = "".join(f'<i class="seg {sev}" style="flex:{n}"></i>' for sev, n in counts.items() if n)
    stats = "".join(
        f'<div class="stat {sev}"><b>{n}</b> <span>{_SYMBOLS[sev]} {_LABELS[sev]}</span></div>'
        for sev, n in counts.items()
    )
    summary_text = ", ".join(f"{n} {_LABELS[sev].lower()}" for sev, n in counts.items())
    groups = []
    for sev in _SYMBOLS:
        rows = [f for f in findings if f.severity == sev]
        if rows:
            groups.append(
                f'<section class="group" data-severity="{sev}">'
                f"<h2>{_SYMBOLS[sev]} {_LABELS[sev]} priority \u00b7 {len(rows)}</h2>"
                f'<ul>{"".join(_row(f) for f in rows)}</ul></section>'
            )
    body = "".join(groups) if groups else '<p class="empty">No opportunities found in the pages reviewed.</p>'
    plural = "page" if pages == 1 else "pages"
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Site health review: {escape(site)}</title><style>{STYLE}</style></head><body><main>"
        f'<header><h1>Site health review</h1><p class="meta"><code>{escape(site)}</code> \u00b7 '
        f"{pages} {plural} \u00b7 {escape(generated_at)}</p></header>"
        f'<section class="summary"><div class="bar" role="img" aria-label="{escape(summary_text)}">{bar}</div>'
        f'<div class="stats">{stats}</div></section>'
        '<nav id="controls" hidden>'
        '<button type="button" data-filter="all">All</button>'
        '<button type="button" data-filter="high">High</button>'
        '<button type="button" data-filter="medium">Medium</button>'
        '<button type="button" data-filter="low">Low</button>'
        '<input id="q" type="search" placeholder="Search" aria-label="Search findings"></nav>'
        f'<div id="findings">{body}</div><p id="none" hidden>No findings match.</p>'
        '<footer>Read-only review of the pages listed. Findings are opportunities to improve.</footer>'
        f"</main><script>{SCRIPT}</script></body></html>"
    )
