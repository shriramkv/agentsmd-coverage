"""Console, JSON, Markdown, and shields badge reporters."""

from __future__ import annotations

import json
from typing import Any, Dict

from .coverage import ERROR, INFO, WARNING, Coverage

_SYMBOL = {ERROR: "x", WARNING: "!", INFO: "i"}
_BADGE_COLOR = {"A": "brightgreen", "B": "green", "C": "yellow", "D": "orange", "F": "red"}


def to_dict(cov: Coverage, source: str) -> Dict[str, Any]:
    return {
        "source": source,
        "grade": cov.grade(),
        "score": cov.score(),
        "root_has_agents": cov.root_has_agents,
        "significant_dirs": cov.significant_total,
        "significant_covered": cov.significant_covered,
        "inherited_coverage": round(cov.inherited_ratio(), 3),
        "package_boundaries": cov.boundary_total,
        "boundaries_with_local_agents": cov.boundary_local,
        "boundary_coverage": round(cov.boundary_ratio(), 3),
        "findings": [
            {"rule": f.rule, "severity": f.severity, "message": f.message, "where": f.where}
            for f in cov.sorted()
        ],
    }


def console(cov: Coverage, source: str) -> str:
    lines = ["agentsmd-coverage  %s" % source]
    for f in cov.sorted():
        lines.append("  [%s] %-30s %s  (%s)" % (_SYMBOL.get(f.severity, "?"), f.rule, f.message, f.where))
    if not cov.findings:
        lines.append("  full coverage, nothing to flag")
    lines.append("")
    lines.append(
        "root AGENTS.md: %s   significant dirs covered: %d/%d   boundaries with local: %d/%d"
        % (
            "yes" if cov.root_has_agents else "no",
            cov.significant_covered,
            cov.significant_total,
            cov.boundary_local,
            cov.boundary_total,
        )
    )
    lines.append("grade %s  score %d/100" % (cov.grade(), cov.score()))
    return "\n".join(lines)


def markdown(cov: Coverage, source: str) -> str:
    lines = ["# agentsmd-coverage report", "", "**Source:** `%s`" % source, ""]
    lines.append("**Grade:** %s  **Score:** %d/100" % (cov.grade(), cov.score()))
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("| --- | --- |")
    lines.append("| Root AGENTS.md | %s |" % ("yes" if cov.root_has_agents else "no"))
    lines.append("| Significant dirs covered | %d / %d |" % (cov.significant_covered, cov.significant_total))
    lines.append("| Package boundaries with local AGENTS.md | %d / %d |" % (cov.boundary_local, cov.boundary_total))
    lines.append("")
    if cov.findings:
        lines.append("| Severity | Rule | Where | Message |")
        lines.append("| --- | --- | --- | --- |")
        for f in cov.sorted():
            lines.append("| %s | `%s` | `%s` | %s |" % (f.severity, f.rule, f.where, f.message.replace("|", "\\|")))
    else:
        lines.append("Full coverage, nothing to flag.")
    return "\n".join(lines)


def badge(cov: Coverage) -> Dict[str, Any]:
    grade = cov.grade()
    return {
        "schemaVersion": 1,
        "label": "AGENTS.md coverage",
        "message": "%s (%d%%)" % (grade, int(round(cov.inherited_ratio() * 100))),
        "color": _BADGE_COLOR.get(grade, "lightgrey"),
    }


def as_json(cov: Coverage, source: str) -> str:
    return json.dumps(to_dict(cov, source), indent=2, sort_keys=True)


def badge_json(cov: Coverage) -> str:
    return json.dumps(badge(cov), indent=2, sort_keys=True)
