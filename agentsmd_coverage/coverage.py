"""Coverage computation, findings, and grading for AGENTS.md."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .scan import Scan, covered

ERROR = "error"
WARNING = "warning"
INFO = "info"

_ORDER = {ERROR: 0, WARNING: 1, INFO: 2}


@dataclass
class Finding:
    rule: str
    severity: str
    message: str
    where: str

    def sort_key(self):
        return (_ORDER.get(self.severity, 9), self.rule, self.where)


@dataclass
class Coverage:
    root_has_agents: bool = False
    significant_total: int = 0
    significant_covered: int = 0
    boundary_total: int = 0
    boundary_local: int = 0
    findings: List[Finding] = field(default_factory=list)

    def inherited_ratio(self) -> float:
        if self.significant_total == 0:
            return 1.0
        return self.significant_covered / self.significant_total

    def boundary_ratio(self) -> float:
        if self.boundary_total == 0:
            return 1.0
        return self.boundary_local / self.boundary_total

    def score(self) -> int:
        # 30 root presence, 40 inherited coverage, 30 local coverage at boundaries.
        root_pts = 30 if self.root_has_agents else 0
        inherited_pts = 40 * self.inherited_ratio()
        boundary_pts = 30 * self.boundary_ratio()
        return int(round(root_pts + inherited_pts + boundary_pts))

    def grade(self) -> str:
        s = self.score()
        if s >= 90:
            return "A"
        if s >= 80:
            return "B"
        if s >= 70:
            return "C"
        if s >= 60:
            return "D"
        return "F"

    def counts(self):
        out = {ERROR: 0, WARNING: 0, INFO: 0}
        for f in self.findings:
            out[f.severity] = out.get(f.severity, 0) + 1
        return out

    def sorted(self) -> List[Finding]:
        return sorted(self.findings, key=lambda f: f.sort_key())


def analyze(scan: Scan, threshold: int = 2, max_listed: int = 40) -> Coverage:
    agents_dirs = scan.agents_dirs()
    cov = Coverage(root_has_agents=("" in agents_dirs))

    significant = scan.significant(threshold)
    boundaries = scan.boundaries()

    cov.significant_total = len(significant)
    cov.boundary_total = len(boundaries)

    if not cov.root_has_agents:
        cov.findings.append(
            Finding(
                "agents/no-root",
                ERROR,
                "repository root has no AGENTS.md; add one to define baseline agent conventions",
                where=".",
            )
        )

    orphan_count = 0
    for d in sorted(significant, key=lambda x: x.path):
        if covered(d.path, agents_dirs):
            cov.significant_covered += 1
        else:
            orphan_count += 1
            if orphan_count <= max_listed:
                label = "package" if d.is_boundary else "code directory"
                cov.findings.append(
                    Finding(
                        "agents/orphan-directory",
                        WARNING,
                        "%s has no governing AGENTS.md (none at this path or any ancestor)"
                        % label,
                        where=d.path or ".",
                    )
                )
    if orphan_count > max_listed:
        cov.findings.append(
            Finding(
                "agents/orphan-directory",
                WARNING,
                "and %d more directories with no governing AGENTS.md"
                % (orphan_count - max_listed),
                where="(summary)",
            )
        )

    boundary_missing = 0
    for d in sorted(boundaries, key=lambda x: x.path):
        if d.has_agents:
            cov.boundary_local += 1
        else:
            boundary_missing += 1
            if boundary_missing <= max_listed and covered(d.path, agents_dirs):
                # It inherits an AGENTS.md but a package boundary benefits from a local one.
                cov.findings.append(
                    Finding(
                        "agents/boundary-no-local",
                        INFO,
                        "package boundary relies on an ancestor AGENTS.md; a local one can "
                        "capture package-specific conventions",
                        where=d.path or ".",
                    )
                )

    return cov
