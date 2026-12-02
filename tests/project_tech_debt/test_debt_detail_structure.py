"""Debt details mark the area field and the standard sections, read by key whatever the labels."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).parents[2] / "skills" / "project-tech-debt"
SCRIPT = SKILL / "scripts" / "scaffold_tech_debt.py"
sys.path.insert(0, str(SKILL / "scripts"))

import document_contract  # noqa: E402

SECTIONS = ("document.context", "debt.impact", "debt.options", "debt.recommendation", "debt.notes")


class DebtDetailStructureTest(unittest.TestCase):
    def add_debt(self, language: str) -> str:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / "_docs/APP-DEMO").mkdir(parents=True)
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO", "--project-root", str(root),
                                 "--language", language, "--author", "Tester", "--add", "--area", "src/search.py",
                                 "--description", "Missing search index", "--title", "Missing search index"],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return (root / "_docs/APP-DEMO/_tech_debt/TD-0001.md").read_text(encoding="utf-8")

    def test_scaffold_marks_the_area_field_and_the_standard_sections(self) -> None:
        for language in ("it", "en"):
            with self.subTest(language=language):
                text = self.add_debt(language)
                self.assertIn("<!-- jumpyspec:field debt.area -->\n- **Area**: `src/search.py`\n", text)
                for key in SECTIONS:
                    self.assertIsNotNone(document_contract.section(text, key), key)
                self.assertIn("| # | Pattern |", document_contract.section(text, "debt.options").group("body"))

    def test_sections_are_read_by_key_whatever_the_labels(self) -> None:
        text = ("<!--\ndocument-schema: jumpyspec.document/v1\n-->\n# TD-0001 - Fehlender Index\n\n"
                "<!-- jumpyspec:section debt.recommendation -->\n## Empfohlene Lösung\n\nIndex anlegen.\n\n"
                "## Abschluss\n\nFrei.\n")
        body = document_contract.section(text, "debt.recommendation").group("body")
        self.assertIn("Index anlegen.", body)
        self.assertNotIn("Frei.", body)
        self.assertIsNone(document_contract.section(text, "debt.impact"))


if __name__ == "__main__":
    unittest.main()
