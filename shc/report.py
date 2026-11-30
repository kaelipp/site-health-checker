import json
from dataclasses import asdict

from .models import Finding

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
