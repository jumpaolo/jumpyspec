"""Severity is written as a stable value, '[key] - label', and read by its key in any language."""
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[2]
SKILLS = ROOT / "skills"
sys.path.insert(0, str(ROOT / "contracts/documents/v1/scripts"))

import document_contract  # noqa: E402


class StableValuesTest(unittest.TestCase):
    def run_scaffold(self, skill: str, script: str, root: Path, *args: str) -> None:
        result = subprocess.run([sys.executable, "-B", str(SKILLS / skill / "scripts" / script), "APP-DEMO",
                                 "--project-root", str(root), "--author", "Tester", *args],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_issue_and_debt_severity_are_written_with_the_key_and_the_english_label(self) -> None:
        for language in ("it", "en"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / "_docs/APP-DEMO").mkdir(parents=True)
                self.run_scaffold("project-issue-tracker", "scaffold_issues.py", root, "--language", language)
                self.run_scaffold("project-issue-tracker", "scaffold_issues.py", root, "--language", language, "--add",
                                  "--title", "Slow search", "--area", "API", "--severity", "high")
                self.run_scaffold("project-tech-debt", "scaffold_tech_debt.py", root, "--language", language, "--add",
                                  "--area", "src/search.py", "--description", "Missing index", "--severity", "low")
                docs = root / "_docs/APP-DEMO"
                issue = (docs / "_issues/ISS-0001.md").read_text(encoding="utf-8")
                debt = (docs / "_tech_debt/TD-0001.md").read_text(encoding="utf-8")
                self.assertRegex(issue, r"\*\*[^*]+\*\*: \[high\] - High\n")
                self.assertIn("| [high] - High |", (docs / "_issues/00_issues.md").read_text(encoding="utf-8"))
                self.assertRegex(debt, r"\*\*[^*]+\*\*: \[low\] - Low\n")
                self.assertIn("| [low] - Low |", (docs / "_tech_debt/00_tech_debt.md").read_text(encoding="utf-8"))

    def test_values_are_read_by_key_whatever_the_label(self) -> None:
        self.assertEqual(document_contract.stable_key("severity", "[high] - Hoch"), ("high", "Hoch"))
        self.assertEqual(document_contract.stable_key("severity", "[unassessed]"), ("unassessed", ""))
        for value in ("Alta", "High", "[urgent] - Urgent"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Unknown severity value"):
                document_contract.stable_key("severity", value)
        self.assertEqual(document_contract.severity("medium"), "[medium] - Medium")
        self.assertEqual(document_contract.severity(None, default="unassessed"), "[unassessed] - To assess")
        for label in ("Media", "Medium"):
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "Unrecognized severity"):
                document_contract.severity(label)

    def test_unknown_well_formed_markers_are_ignored(self) -> None:
        text = ("<!--\ndocument-schema: jumpyspec.document/v1\n-->\n<!-- jumpyspec:section future.widget -->\n"
                "## Widget\n\nLater.\n\n<!-- jumpyspec:section story.objective -->\n## Ziel\n\nGoal.\n")
        self.assertEqual(document_contract.section(text, "story.objective").group("body").strip(), "Goal.")
        with self.assertRaisesRegex(ValueError, "Invalid semantic identifier"):
            document_contract.section(text.replace("story.objective -->", "story.objective extra -->"), "story.objective")


if __name__ == "__main__":
    unittest.main()
