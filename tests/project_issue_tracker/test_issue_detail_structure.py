"""Issue details mark the area field and the standard sections, read by key whatever the labels."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).parents[2] / "skills" / "project-issue-tracker"
SCRIPT = SKILL / "scripts" / "scaffold_issues.py"
sys.path.insert(0, str(SKILL / "scripts"))

import document_contract  # noqa: E402

SECTIONS = ("issue.symptom", "issue.evidence", "issue.reproduction", "issue.impact", "issue.triage",
            "issue.resolution", "issue.verification", "issue.notes")


class IssueDetailStructureTest(unittest.TestCase):
    def add_issue(self, language: str) -> str:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / "_docs/APP-DEMO").mkdir(parents=True)
        common = [sys.executable, "-B", str(SCRIPT), "APP-DEMO", "--project-root", str(root), "--language", language,
                  "--author", "Tester"]
        for extra in ([], ["--add", "--title", "Slow search", "--area", "Backend / search"]):
            result = subprocess.run(common + extra, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
        return (root / "_docs/APP-DEMO/_issues/ISS-0001.md").read_text(encoding="utf-8")

    def test_scaffold_marks_the_area_field_and_the_standard_sections(self) -> None:
        for language in ("it", "en"):
            with self.subTest(language=language):
                text = self.add_issue(language)
                self.assertIn("<!-- jumpyspec:field issue.area -->\n- **Area**: Backend / search\n", text)
                for key in SECTIONS:
                    self.assertIsNotNone(document_contract.section(text, key), key)
                self.assertIsNone(document_contract.section(text, "issue.diagnosis"), "diagnosis is optional")

    def test_sections_are_read_by_key_whatever_the_labels(self) -> None:
        text = ("<!--\ndocument-schema: jumpyspec.document/v1\n-->\n# ISS-0001 - Langsame Suche\n\n"
                "<!-- jumpyspec:section issue.symptom -->\n## Symptom (de)\n\nSuche dauert zehn Sekunden.\n\n"
                "<!-- jumpyspec:section issue.diagnosis -->\n## Diagnose\n\nFehlender Index.\n\n## Aktualisierung\n\nFrei.\n")
        self.assertIn("Suche dauert zehn Sekunden.", document_contract.section(text, "issue.symptom").group("body"))
        self.assertIn("Fehlender Index.", document_contract.section(text, "issue.diagnosis").group("body"))
        self.assertNotIn("Frei.", document_contract.section(text, "issue.diagnosis").group("body"))
        self.assertIsNone(document_contract.section(text, "issue.notes"))


if __name__ == "__main__":
    unittest.main()
