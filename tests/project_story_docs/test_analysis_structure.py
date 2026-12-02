"""Standard analysis sections and identified open questions with their state."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).parents[2] / "skills" / "project-story-docs"
SCRIPT = SKILL / "scripts" / "scaffold_story_docs.py"
sys.path.insert(0, str(SKILL / "scripts"))

import document_contract  # noqa: E402

SECTIONS = ("document.scope", "story.activities", "story.impacts", "story.assumptions", "story.open_points")

ANALYSIS = """<!--
document-schema: jumpyspec.document/v1
-->
<!-- jumpyspec:section story.assumptions -->
## Annahmen

- **PA09** Not an open question: assumptions carry no entries.

<!-- jumpyspec:section story.open_points -->
## Offene Punkte

- **PA01** [open] - Which export format comes first,
  and for which users.
- **PA02** [resolved] - (D07) Results are paginated on the server.
- **PA04** [resolved] - (F01T01) Index rebuilt nightly.
- Free note without a code.

```text
- **PA08** [open] - Example only.
```
"""


class AnalysisStructureTest(unittest.TestCase):
    def scaffold(self, language: str) -> str:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO-001", "--project-root", str(root),
                                 "--language", language], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return (root / "_docs/APP-DEMO/APP-DEMO-001/01_analysis.md").read_text(encoding="utf-8")

    def test_scaffold_marks_the_five_standard_sections_without_placeholder_entries(self) -> None:
        labels = ("Scope", "Main activities", "Impacts", "Assumptions", "Open questions")
        for language in ("it", "en"):
            with self.subTest(language=language):
                text = self.scaffold(language)
                for key, label in zip(SECTIONS, labels):
                    found = document_contract.section(text, key)
                    self.assertIsNotNone(found, key)
                    self.assertIn(f"## {label}\n", found.group(0))
                self.assertEqual(document_contract.entries(text, "story.open_points"), [], "no placeholder entries")
                self.assertNotIn("story.assumptions", document_contract.contract()["entries"])

    def test_open_questions_are_read_by_code_whatever_the_labels(self) -> None:
        self.assertEqual(document_contract.entries(ANALYSIS, "story.open_points"), ["PA01", "PA02", "PA04"])
        self.assertEqual(document_contract.entry(ANALYSIS, "story.open_points", "PA01"),
                         "[open] - Which export format comes first,\nand for which users.")
        self.assertIsNone(document_contract.entry(ANALYSIS, "story.open_points", "PA08"))
        states = [document_contract.open_point_state(document_contract.entry(ANALYSIS, "story.open_points", code))
                  for code in ("PA01", "PA02", "PA04")]
        self.assertEqual(states, [("open", None), ("resolved", "D07"), ("resolved", "F01T01")])

    def test_invalid_open_question_states_are_rejected(self) -> None:
        for value, message in (("Which format comes first.", "without a state"),
                               ("(Open) Which format.", "without a state"),
                               ("[maybe] - Which format.", "Unknown open point state"),
                               ("[open] - (D07) Which format.", "Invalid open point reference"),
                               ("[resolved] - (next week) Which format.", "Invalid open point reference")):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, message):
                document_contract.open_point_state(value)
        with self.assertRaisesRegex(ValueError, "Duplicate entry identifiers in story.open_points: PA02"):
            document_contract.entries(ANALYSIS.replace("PA04", "PA02"), "story.open_points")

    def test_open_questions_live_only_in_the_analysis(self) -> None:
        for language, heading in (("it", "Punti aperti"), ("en", "Open questions")):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as temporary:
                result = subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO-001", "--project-root", temporary,
                                         "--language", language, "--with-design"],
                                        capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(result.returncode, 0, result.stderr)
                design = (Path(temporary) / "_docs/APP-DEMO/APP-DEMO-001/04_design.md").read_text(encoding="utf-8")
                self.assertNotIn("jumpyspec:section", design, "the design carries no section markers")
                self.assertNotIn(heading.lower(), design.lower())


if __name__ == "__main__":
    unittest.main()
