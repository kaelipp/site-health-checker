# HTML report Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `--html PATH` to the CLI, producing one self-contained, printable HTML report from the existing findings.

**Architecture:** `to_html` in `shc/report.py` builds the page from `Finding` objects with the standard library only; CSS and JS live as string constants in a new `shc/report_assets.py`. The CLI computes the page count and site name and passes them in. Checks, rate limits, Markdown and JSON output are untouched.

**Tech Stack:** Python 3 standard library (`html.escape`, `datetime`), pytest.

**Spec:** `docs/superpowers/specs/2026-12-10-html-report-design.md`

## Global Constraints

- Standard library only; no new entries in `requirements.txt`.
- One file, offline: no `<link>`, no `src=` or `href=` to other hosts, no `@import`, no web fonts.
- Every string that comes from findings, URLs or the CLI is passed through `html.escape` before it enters the page.
- Severity is shown by symbol and label as well as color: ▲ High, ■ Medium, ● Low.
- Red is used for High only. Medium and Low differ by symbol, label and gray tone.
- Neutral professional look as written in the spec's Look section; no tinted stat cards, no pill buttons.
- Existing behavior unchanged: Markdown stays the default output; the existing tests keep passing.
- Files are written as UTF-8.

## Review Focus

- A finding detail such as `<script>alert(1)</script> & more` must show as text, never run (Task 1).
- Zero findings: the page still renders with all counts at 0 and a plain "No opportunities found" line (Task 1).
- Very long unbroken URLs or details must wrap, not force horizontal scrolling (Task 2).
- With JavaScript off, every finding is still visible; the filter and search controls stay hidden (Task 2).
- Non-ASCII text in a finding survives the round trip to the file, and the page declares UTF-8 (Task 3).

---

### Task 1: Page structure and content

**Files:**
- Create: `tests/test_report_html.py`
- Modify: `shc/report.py`

**Interfaces:**
- Consumes: `Finding(check, severity, url, detail)` from `shc/models.py`.
- Produces: `to_html(findings: list[Finding], *, site: str, pages: int, generated_at: str) -> str` in `shc/report.py`. Returns a complete document string beginning with `<!doctype html>`.

- [ ] **Step 1: Write the failing tests** in `tests/test_report_html.py`, using a `SAMPLE` list of three findings (one per severity):
  - `test_summary_counts_and_labels`: output contains `>2<` style counts for a list with two High, one Medium; contains "High", "Medium", "Low", the site name, `pages` and `generated_at` values.
  - `test_findings_grouped_in_priority_order`: the index of "High priority" is less than "Medium priority", which is less than "Low priority"; an empty group is omitted.
  - `test_finding_text_is_escaped`: a finding with detail `<script>alert(1)</script> & more` yields `&lt;script&gt;` and `&amp; more`, and the literal `<script>alert(1)` appears nowhere except in the page's own script element (assert the count of `<script` equals the count in the zero-finding render).
  - `test_zero_findings_renders_message`: `to_html([], ...)` contains "No opportunities found" and a zero count for each severity.
  - `test_severity_has_symbol_and_label`: each group heading contains its symbol (▲, ■, ●) and label.

- [ ] **Step 2: Run `python -m pytest tests/test_report_html.py -q`.** Expected: FAIL with `ImportError` for `to_html`.

- [ ] **Step 3: Implement `to_html` in `shc/report.py`.** Build the markup with f-strings and `html.escape`. Structure: heading block, summary (proportional bar with flex values equal to the counts, then three counts), group sections each holding rows (symbol, check, URL path in a `<code>` element, detail), footer line "Read-only review of the pages listed. Findings are opportunities to improve." Leave `<style>` and `<script>` as empty elements for Task 2.

- [ ] **Step 4: Run `python -m pytest tests/test_report_html.py -q`.** Expected: PASS.

- [ ] **Step 5: Commit** `feat: add to_html report builder`.

### Task 2: Look, filter, print

**Files:**
- Create: `shc/report_assets.py`
- Modify: `shc/report.py` (insert the constants), `tests/test_report_html.py`

**Interfaces:**
- Consumes: the markup from Task 1. Group sections carry `data-severity="high|medium|low"`; each row is an element with class `finding`; the filter bar element has `id="controls"` and the `hidden` attribute; filter buttons carry `data-filter`; the search box has `id="q"`.
- Produces: `STYLE: str` (CSS) and `SCRIPT: str` (JS) in `shc/report_assets.py`, embedded by `to_html` inside `<style>` and `<script>`.

- [ ] **Step 1: Write the failing tests** in `tests/test_report_html.py`:
  - `test_page_is_self_contained`: output contains none of `<link`, `@import`, ` src=`, and no `href="http`.
  - `test_long_unbroken_text_wraps`: output contains `overflow-wrap`.
  - `test_print_rules_present`: output contains `@media print` and a rule that hides `#controls`.
  - `test_findings_visible_without_script`: with the `<script>` element removed from the output, every sample finding's check name is still in the page and `id="controls"` still carries `hidden`.
  - `test_red_only_for_high`: the CSS declares the danger color once, and only on a selector containing `high`.

- [ ] **Step 2: Run the new tests.** Expected: FAIL.

- [ ] **Step 3: Write `STYLE` in `shc/report_assets.py`.** Follow the spec's Look section: system sans-serif text, monospace for `code`, heavy rule under the heading, hairline rules between rows, text-style filter controls with an underlined active state, two-line rows by default and a four-column grid from a wide breakpoint, `overflow-wrap: anywhere` on row text, `@media print` with black on white, rules kept and `#controls` hidden. Support dark mode only if it takes no extra decisions; otherwise skip it.

- [ ] **Step 4: Write `SCRIPT` in the same file.** On load: remove `hidden` from `#controls`; filter buttons set the active severity (`all` default); the search box matches case-insensitively against row text; groups with no visible rows are hidden; a "No findings match." line shows when nothing is visible. Use `textContent` and `hidden` toggling only.

- [ ] **Step 5: Run `python -m pytest tests/test_report_html.py -q`.** Expected: PASS. Then open a generated file in a headless browser or the user's browser and check the layout at 380 px and 1200 px widths and in print preview.

- [ ] **Step 6: Commit** `feat: style, filter and print rules for the HTML report`.

### Task 3: CLI flag and documentation

**Files:**
- Modify: `shc/cli.py`, `tests/test_cli.py`, `README.md`

**Interfaces:**
- Consumes: `to_html` from Task 1; `run_audit`, `MAX_PAGES_LIMIT` from `shc/audit.py`.
- Produces: the `--html PATH` option on `shc.cli.main`.

- [ ] **Step 1: Write the failing tests** in `tests/test_cli.py`:
  - `test_cli_writes_html_report(server, tmp_path)`: `main([base + "/ok", "--html", str(out), "--min-interval", "0"])` returns 0; the file starts with `<!doctype html>` and contains `charset="utf-8"`; nothing is printed to stdout (use `capsys`).
  - `test_cli_html_and_markdown_together(server, tmp_path)`: with both `--html` and `--out`, both files exist.
  - `test_html_file_keeps_non_ascii(tmp_path)`: call the file-writing path with a finding whose detail is `Überprüfung — 検査`; read the file back as UTF-8 and assert the text is present.

- [ ] **Step 2: Run `python -m pytest tests/test_cli.py -q`.** Expected: the three new tests FAIL.

- [ ] **Step 3: Implement the flag in `shc/cli.py`.** Add `--html` (help: "Write a self-contained HTML report to this file"). Compute `pages = min(len(args.urls), args.max_pages)`, `site` from the hostname of the first URL, `generated_at` as today's ISO date. When `--html` is given, write the file with `encoding="utf-8"`. Print the Markdown report only when neither `--out` nor `--html` is given.

- [ ] **Step 4: Update `README.md`.** Add the `--html` example under Use and list `shc/report_assets.py` under Layout.

- [ ] **Step 5: Run `python -m pytest -q --ignore=tests/test_api.py`.** Expected: all tests PASS (`tests/test_api.py` needs `fastapi` and `httpx`, which this workspace lacks; run it where they are installed).

- [ ] **Step 6: Commit** `feat: add --html option to the CLI`.
