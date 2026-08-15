import json
import os
import unittest

from agentsmd_coverage import report
from agentsmd_coverage.cli import main
from agentsmd_coverage.coverage import ERROR, WARNING, analyze
from agentsmd_coverage.scan import covered, scan_repo

FIX = os.path.join(os.path.dirname(__file__), "fixtures")
GOOD = os.path.join(FIX, "good")
GAPS = os.path.join(FIX, "gaps")


def rules_in(cov):
    return {f.rule for f in cov.findings}


class ScanTests(unittest.TestCase):
    def test_finds_agents_files(self):
        scan = scan_repo(GOOD)
        agents = scan.agents_dirs()
        self.assertIn("", agents)
        self.assertIn("services/api", agents)
        self.assertIn("services/worker", agents)

    def test_detects_boundaries(self):
        scan = scan_repo(GOOD)
        boundary_paths = {d.path for d in scan.boundaries()}
        self.assertIn("services/api", boundary_paths)
        self.assertIn("services/worker", boundary_paths)

    def test_counts_source_files(self):
        scan = scan_repo(GOOD)
        self.assertEqual(scan.dirs["libs/util"].source_count, 2)

    def test_ignores_node_modules(self):
        scan = scan_repo(GAPS)
        self.assertNotIn("node_modules/pkg", scan.dirs)
        self.assertNotIn("node_modules", scan.dirs)


class CoveredHelperTests(unittest.TestCase):
    def test_self_covered(self):
        self.assertTrue(covered("a/b", {"a/b"}))

    def test_ancestor_covered(self):
        self.assertTrue(covered("a/b/c", {"a"}))

    def test_root_covers_all(self):
        self.assertTrue(covered("a/b/c", {""}))

    def test_uncovered(self):
        self.assertFalse(covered("a/b", {"x/y"}))


class CoverageTests(unittest.TestCase):
    def test_good_repo_grades_high(self):
        cov = analyze(scan_repo(GOOD))
        self.assertTrue(cov.root_has_agents)
        self.assertIn(cov.grade(), {"A", "B"})
        self.assertEqual(cov.counts()[ERROR], 0)

    def test_good_repo_full_inherited(self):
        cov = analyze(scan_repo(GOOD))
        self.assertEqual(cov.inherited_ratio(), 1.0)

    def test_gaps_repo_missing_root(self):
        cov = analyze(scan_repo(GAPS))
        self.assertFalse(cov.root_has_agents)
        self.assertIn("agents/no-root", rules_in(cov))

    def test_gaps_repo_has_orphans(self):
        cov = analyze(scan_repo(GAPS))
        self.assertIn("agents/orphan-directory", rules_in(cov))
        self.assertLess(cov.inherited_ratio(), 1.0)

    def test_gaps_repo_low_grade(self):
        cov = analyze(scan_repo(GAPS))
        self.assertIn(cov.grade(), {"D", "F"})

    def test_threshold_excludes_small_dirs(self):
        # With a high threshold, non-boundary code dirs stop counting.
        cov_low = analyze(scan_repo(GAPS), threshold=2)
        cov_high = analyze(scan_repo(GAPS), threshold=99)
        self.assertLessEqual(cov_high.significant_total, cov_low.significant_total)


class ReportTests(unittest.TestCase):
    def test_json_shape(self):
        cov = analyze(scan_repo(GOOD))
        payload = json.loads(report.as_json(cov, GOOD))
        self.assertIn("inherited_coverage", payload)
        self.assertIn("grade", payload)

    def test_badge(self):
        cov = analyze(scan_repo(GOOD))
        badge = json.loads(report.badge_json(cov))
        self.assertEqual(badge["label"], "AGENTS.md coverage")

    def test_markdown_table(self):
        cov = analyze(scan_repo(GAPS))
        md = report.markdown(cov, GAPS)
        self.assertIn("| Metric | Value |", md)


class CliTests(unittest.TestCase):
    def test_good_exit_zero(self):
        self.assertEqual(main([GOOD]), 0)

    def test_gaps_exit_nonzero_due_to_missing_root(self):
        self.assertEqual(main([GAPS]), 1)

    def test_require_root_gate(self):
        self.assertEqual(main([GAPS, "--require-root"]), 1)

    def test_min_coverage_gate(self):
        self.assertEqual(main([GAPS, "--min-coverage", "1.0"]), 1)

    def test_not_a_directory(self):
        self.assertEqual(main([os.path.join(FIX, "nope")]), 2)

    def test_json_runs(self):
        self.assertIn(main([GOOD, "--format", "json"]), (0, 1))


if __name__ == "__main__":
    unittest.main()
