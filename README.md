# site-health-checker

A small, read-only Python tool that reviews a few pages of a website and lists opportunities to improve: broken links, missing page titles and descriptions, images without alt text, heading structure, blocked pinch-zoom, links with no readable name, mixed http/https content, missing security headers, and TLS certificate expiry.

It is deliberately polite: one request per second per host by default, at most 10 pages per run, at most 5 redirect hops, same-site links only, and no requests for `mailto:`, `tel:`, `javascript:` or anchor links.

## Install

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

## Use

```
python -m shc.cli https://example.com/ --max-pages 3 --out report.md
```

For a report to show to other people, write one self-contained HTML file (works offline, prints cleanly):

```
python -m shc.cli https://example.com/ --max-pages 3 --html report.html
```

`--html` and `--out` can be used together; with `--html` alone, no Markdown is printed.

Local API (for learning and demos; bind to localhost only, since it fetches any URL it is given):

```
uvicorn shc.api:app --host 127.0.0.1 --port 8000
curl -X POST localhost:8000/audit -H 'content-type: application/json' \
  -d '{"urls": ["https://example.com/"], "max_pages": 2}'
```

## Tests

```
python -m pytest -q
```

Tests run against a local fixture server (404s, redirect loops, 403 bot-protection responses, PDFs, slow responses), so no external site is contacted.

## Layout

- `shc/html_checks.py` pure HTML checks
- `shc/fetch.py` bounded, rate-limited fetching
- `shc/net_checks.py` links, headers, TLS, mixed content
- `shc/audit.py` combines the checks
- `shc/report.py`, `shc/cli.py`, `shc/api.py` output and interfaces
- `shc/report_assets.py` CSS and JavaScript embedded in the HTML report

Use only on sites you own or have permission to review.
