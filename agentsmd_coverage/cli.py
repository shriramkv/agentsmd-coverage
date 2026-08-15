"""Command line interface for agentsmd-coverage."""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from . import __version__, report
from .coverage import ERROR, analyze
from .scan import scan_repo

_GRADE_RANK = {"A": 4, "B": 3, "C": 2, "D": 1, "F": 0}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentsmd-coverage",
        description="Report AGENTS.md coverage across a repository or monorepo.",
    )
    parser.add_argument("path", nargs="?", default=".", help="repository root (default: .)")
    parser.add_argument(
        "--format",
        choices=["console", "json", "markdown", "badge"],
        default="console",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=2,
        help="minimum source files for a non-boundary directory to count (default: 2)",
    )
    parser.add_argument(
        "--min-grade",
        choices=list(_GRADE_RANK),
        help="exit non-zero if the grade is below this",
    )
    parser.add_argument(
        "--min-coverage",
        type=float,
        help="exit non-zero if inherited coverage ratio is below this (0..1)",
    )
    parser.add_argument(
        "--require-root",
        action="store_true",
        help="exit non-zero if the repo root has no AGENTS.md",
    )
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        help="extra directory name to ignore (repeatable)",
    )
    parser.add_argument("--version", action="version", version="agentsmd-coverage %s" % __version__)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not os.path.isdir(args.path):
        sys.stderr.write("error: not a directory: %s\n" % args.path)
        return 2

    scan = scan_repo(args.path, ignores=set(args.ignore))
    cov = analyze(scan, threshold=args.threshold)

    if args.format == "json":
        print(report.as_json(cov, args.path))
    elif args.format == "markdown":
        print(report.markdown(cov, args.path))
    elif args.format == "badge":
        print(report.badge_json(cov))
    else:
        print(report.console(cov, args.path))

    gate = False
    if args.min_grade and _GRADE_RANK[cov.grade()] < _GRADE_RANK[args.min_grade]:
        gate = True
    if args.min_coverage is not None and cov.inherited_ratio() < args.min_coverage:
        gate = True
    if args.require_root and not cov.root_has_agents:
        gate = True

    if gate:
        return 1
    # Default: no gate flags means only a missing root (a genuine error) fails.
    if (
        args.min_grade is None
        and args.min_coverage is None
        and not args.require_root
        and cov.counts()[ERROR] > 0
    ):
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
