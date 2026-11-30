import argparse
import sys

from .audit import MAX_PAGES_LIMIT, run_audit
from .report import to_markdown


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="shc", description="Read-only, rate-limited site health checker.")
    p.add_argument("urls", nargs="+", help="Page URLs to review")
    p.add_argument("--out", help="Write the Markdown report to this file")
    p.add_argument("--max-pages", type=int, default=5, help=f"Pages to review (max {MAX_PAGES_LIMIT})")
    p.add_argument("--min-interval", type=float, default=1.0, help="Seconds between requests to one host")
    args = p.parse_args(argv)
    if not 1 <= args.max_pages <= MAX_PAGES_LIMIT:
        p.error(f"--max-pages must be between 1 and {MAX_PAGES_LIMIT}")
    findings = run_audit(args.urls, min_interval=args.min_interval, max_pages=args.max_pages)
    report = to_markdown(findings)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(report)
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
