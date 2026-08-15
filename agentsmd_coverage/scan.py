"""Walk a repository and classify directories.

A directory is *significant* if it holds a meaningful amount of source code or is
a package boundary (it carries a build/package manifest). Those are the places an
AGENTS.md is worth having. Everything else (asset folders, empty scaffolding,
generated output) is ignored so the coverage number reflects real code.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Set

SOURCE_EXTENSIONS = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs",
    ".java", ".kt", ".kts", ".rb", ".c", ".cc", ".cpp", ".cxx", ".h",
    ".hpp", ".cs", ".php", ".swift", ".scala", ".m", ".mm", ".sh",
    ".bash", ".sql", ".r", ".jl", ".ex", ".exs", ".clj", ".dart", ".lua",
}

MANIFESTS = {
    "package.json", "pyproject.toml", "setup.py", "setup.cfg", "go.mod",
    "cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts", "gemfile",
    "composer.json", "build.sbt", "mix.exs", "csproj", "deno.json",
}

DEFAULT_IGNORES = {
    ".git", "node_modules", ".venv", "venv", "env", "__pycache__", "dist",
    "build", "target", ".mypy_cache", ".pytest_cache", ".idea", ".vscode",
    "vendor", ".tox", "coverage", ".next", "out", "bin", "obj", ".cache",
    ".gradle", ".ruff_cache", "site-packages", ".terraform",
}

AGENTS_FILE = "agents.md"


@dataclass
class DirInfo:
    path: str          # relative to repo root, "" for root
    source_count: int = 0
    is_boundary: bool = False
    has_agents: bool = False


@dataclass
class Scan:
    root: str
    dirs: Dict[str, DirInfo] = field(default_factory=dict)

    def significant(self, threshold: int) -> List[DirInfo]:
        return [
            d
            for d in self.dirs.values()
            if d.is_boundary or d.source_count >= threshold
        ]

    def boundaries(self) -> List[DirInfo]:
        return [d for d in self.dirs.values() if d.is_boundary]

    def agents_dirs(self) -> Set[str]:
        return {p for p, d in self.dirs.items() if d.has_agents}


def _is_manifest(name: str) -> bool:
    lower = name.lower()
    if lower in MANIFESTS:
        return True
    if lower.endswith(".csproj"):
        return True
    return False


def scan_repo(root: str, ignores: Set[str] = None) -> Scan:
    ignore_set = set(DEFAULT_IGNORES)
    if ignores:
        ignore_set |= {i.lower() for i in ignores}

    result = Scan(root=root)
    root = os.path.abspath(root)

    for current, subdirs, files in os.walk(root):
        subdirs[:] = [d for d in subdirs if d.lower() not in ignore_set and not _hidden_ignored(d)]
        rel = os.path.relpath(current, root)
        rel = "" if rel == "." else rel.replace(os.sep, "/")

        info = result.dirs.setdefault(rel, DirInfo(path=rel))
        for name in files:
            lower = name.lower()
            if lower == AGENTS_FILE:
                info.has_agents = True
            if _is_manifest(name):
                info.is_boundary = True
            ext = os.path.splitext(name)[1].lower()
            if ext in SOURCE_EXTENSIONS:
                info.source_count += 1

    return result


def _hidden_ignored(name: str) -> bool:
    # Skip hidden directories except a few that can carry code we care about.
    if not name.startswith("."):
        return False
    return name not in {".github"}


def covered(rel_path: str, agents_dirs: Set[str]) -> bool:
    """A directory is covered if it or any ancestor within the repo has AGENTS.md."""
    if rel_path in agents_dirs:
        return True
    parts = rel_path.split("/") if rel_path else []
    for i in range(len(parts)):
        ancestor = "/".join(parts[:i])
        if ancestor in agents_dirs:
            return True
    return "" in agents_dirs
