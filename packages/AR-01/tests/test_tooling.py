#!/usr/bin/env python3
"""Offline tests for 1.0.0 tooling: probe result extractor and fmt approximation."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

ext = load("extract", "iac/scripts/extract_probe_result.py")
lint = load("lint", "tests/hcl_fmt_lint.py")
FIX = ROOT / "tests/fixtures"

class Extractor(unittest.TestCase):
    def test_pass_with_console_prefixes(self):
        report, msg = ext.evaluate((FIX / "console-pass.log").read_text())
        self.assertEqual(msg, "ok")
        self.assertEqual(report["observed"], 1)

    def test_fail_is_not_accepted(self):
        self.assertEqual(ext.evaluate((FIX / "console-fail.log").read_text())[1], "probe reported FAIL")

    def test_incomplete_is_not_accepted(self):
        self.assertIsNone(ext.evaluate((FIX / "console-incomplete.log").read_text())[0])

    def test_missing_check_is_not_accepted(self):
        text = (FIX / "console-pass.log").read_text().replace("C07-storage-version-restore", "C99-other")
        self.assertIn("unexpected check set", ext.evaluate(text)[1])

class FmtApproximation(unittest.TestCase):
    def _issues(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.tf"
            p.write_text(text)
            return lint.lint(p)

    def test_accepts_canonical(self):
        self.assertEqual(self._issues('resource "a" "b" {\n  name  = "x"\n  count = 1\n  tags = {\n    k = "v"\n  }\n}\n'), [])

    def test_detects_misalignment_and_indent(self):
        self.assertTrue(self._issues('resource "a" "b" {\n  name = "x"\n  count = 1\n}\n'))
        self.assertTrue(self._issues('resource "a" "b" {\n   name = "x"\n}\n'))

    def test_package_files_have_no_findings(self):
        base = ROOT / "iac"
        files = sorted(base.rglob("*.tf")) + sorted(base.rglob("*.tftest.hcl"))
        self.assertEqual([i for f in files for i in lint.lint(f)], [])

if __name__ == "__main__":
    unittest.main(verbosity=2)
