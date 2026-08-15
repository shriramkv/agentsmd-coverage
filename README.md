# agentsmd-coverage

Report [AGENTS.md](https://agents.md) coverage across a repository or monorepo.
It scans your tree, finds the directories that hold real code or mark a package
boundary, and tells you which of them have a governing AGENTS.md and which do not.
The result is an A-F grade you can gate on in CI.

AGENTS.md is the AAIF hosted, open convention for giving coding agents the context
they need: build steps, conventions, gotchas. A single file at the repo root is a
good start, but in a monorepo the interesting conventions live in each package.
This tool measures how completely that context is in place.

## Why

Teams adopt AGENTS.md, add one at the root, and stop. Six months later half the
packages have their own build quirks that no AGENTS.md captures, and agents (and
new engineers) keep getting them wrong. There is no easy way to see the gap.
agentsmd-coverage turns "do we have good agent docs" into a number you can track
and defend.

## Install

Standard library only. Python 3.9 or newer.

```bash
git clone https://github.com/shriramkv/agentsmd-coverage.git
cd agentsmd-coverage
python3 -m agentsmd_coverage /path/to/your/repo
```

## Usage

```bash
agentsmd-coverage [PATH] [--format console|json|markdown|badge]
                         [--threshold N]
                         [--min-grade A|B|C|D|F]
                         [--min-coverage 0..1]
                         [--require-root]
                         [--ignore DIR]
```

Examples:

```bash
# Review the current repo
agentsmd-coverage .

# Fail CI unless every code area has a governing AGENTS.md
agentsmd-coverage . --min-coverage 1.0 --require-root

# JSON for a dashboard, or a shields.io badge for the README
agentsmd-coverage . --format json
agentsmd-coverage . --format badge > coverage-badge.json
```

## How coverage is measured

The scanner classifies every directory:

- **Significant**: it holds at least `--threshold` source files (default 2), or it
  is a **package boundary** (it carries a manifest such as `package.json`,
  `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, and similar).
- Common noise (`node_modules`, `.venv`, `dist`, `build`, `target`, and friends)
  is ignored so the number reflects code you actually maintain.

A directory is **covered** if it or any ancestor within the repo has an AGENTS.md,
matching how agents resolve the nearest file. On top of that, package boundaries
are checked for a **local** AGENTS.md, because one distant root file rarely
captures package-specific conventions.

## Grading

The score has three parts:

- 30 points: the repo root has an AGENTS.md
- 40 points: fraction of significant directories with a governing AGENTS.md
- 30 points: fraction of package boundaries with their own local AGENTS.md

A is 90+, B 80+, C 70+, D 60+, F below. A missing root AGENTS.md is reported as an
error and, with no other gate set, fails the run on its own.

## CI

```yaml
- name: Check AGENTS.md coverage
  run: |
    pip install .
    agentsmd-coverage . --min-coverage 0.8 --require-root
```

Pairs naturally with `agentsmd-init` (scaffold a starter AGENTS.md) and
`agentsmd-lint` (check the content of the files this tool says you are missing).

## Tests

```bash
python3 -m unittest discover -s tests
```

## License

MIT. See [LICENSE](LICENSE).
