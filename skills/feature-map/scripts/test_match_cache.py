# Part of the Human-Approved Agent Playbook by DababonPro IT Solutions.
# Copyright (c) 2026 DababonPro IT Solutions. MIT licence; full text in the LICENSE file in this skill's folder.
"""Regression checks for repeated glob matches and proof gating."""
import unittest
from pathlib import Path

import check_feature_map as cfm
import test_check_feature_map as fixtures


class MatchCacheTest(unittest.TestCase):
    def test_many_paths_reuse_one_glob_and_new_patterns_are_bounded(self):
        translate = cfm.glob_to_regex
        translate.cache_clear()
        self.addCleanup(translate.cache_clear)
        for index in range(1000):
            self.assertTrue(cfm.matches(f"src/part{index}/item.py", ["src/**/*.py"]))
        self.assertEqual(translate.cache_info().misses, 1)
        self.assertEqual(translate.cache_info().hits, 999)
        for index in range(515):
            translate(f"lib/{index}/**")
        self.assertEqual(translate.cache_info().currsize, 512)
        self.assertFalse(cfm.matches("src/item.json", ["src/**/*.py"]))

    def test_deleted_test_stops_proofs_even_with_a_source_change(self):
        repo = fixtures.FeatureMapTest()
        self.addCleanup(repo.doCleanups)
        repo.setUp()
        repo.write("src/contact/form.py", "x = 2\n")
        Path("tests/check_contact.py").unlink()
        report = cfm.check("main", "features.toml", worktree=True, run=True)
        self.assertEqual([item["id"] for item in report.touched], ["contact"])
        self.assertEqual([f.split(":")[0] for f in report.failures], ["TEST-REMOVED"])
        self.assertEqual(report.proofs, [])
