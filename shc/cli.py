import argparse
import sys
from datetime import date
from urllib.parse import urlparse

from .audit import MAX_PAGES_LIMIT, run_audit
from .report import to_html, to_markdown


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="shc", description="Read-only, rate-limited site health checker.")
    p.add_argument("urls", nargs="+", help="Page URLs to review")
    p.add_argument("--out", help="Write the Markdown report to this file")
    p.add_argument("--html", help="Write a self-contained HTML report to this file")
    p.add_argument("--max-pages", type=int, default=5, help=f"Pages to review (max {MAX_PAGES_LIMIT})")
    p.add_argument("--min-interval", type=float, default=1.0, help="Seconds between requests to one host")
    args = p.parse_args(argv)
    if not 1 <= args.max_pages <= MAX_PAGES_LIMIT:
        p.error(f"--max-pages must be between 1 and {MAX_PAGES_LIMIT}")
    findings = run_audit(args.urls, min_interval=args.min_interval, max_pages=args.max_pages)
    if args.html:
        pages = min(len(args.urls), args.max_pages)
        site = urlparse(args.urls[0]).hostname or args.urls[0]
        with open(args.html, "w", encoding="utf-8") as fh:
            fh.write(to_html(findings, site=site, pages=pages, generated_at=date.today().isoformat()))
    if args.out or not args.html:
        report = to_markdown(findings)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(report)
        else:
            print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
