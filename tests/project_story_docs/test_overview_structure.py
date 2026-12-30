"""Standard overview sections, identified entries, and the story title."""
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

SECTIONS = ("document.context", "story.objective", "story.requirements", "story.constraints", "story.acceptance")
ENTRIES = ("story.requirements", "story.constraints", "story.acceptance")


class OverviewStructureTest(unittest.TestCase):
    def test_retirement_depends_only_on_the_first_token_and_keeps_source_text(self):
        for key, prefix in zip(ENTRIES, ("R", "C", "AC")):
            with self.subTest(key=key):
                codes = [f"{prefix}{i:02}" for i in range(1, 9)]
                values = ["[retired]", "[retired] - (D05) Old\n  continued.", "[retired]\tOld",
                          "[retired] - Old", "[other] Text", "Keep [retired]", "[retired]text", "[RETIRED]"]
                text = ("<!--\ndocument-schema: jumpyspec.document/v1\n-->\n"
                        f"<!-- jumpyspec:section {key} -->\n## Custom\n\n"
                        + "\n".join(f"- **{code}** {value}" for code, value in zip(codes, values)))
                text = text.replace("\n", "\r\n")
                items = document_contract.overview_entries(text, key)
                self.assertEqual(document_contract.entries(text, key), codes)
                self.assertEqual(document_contract.active_entries(text, key), codes[4:])
                self.assertEqual([x.text for x in items], ["", "Old\n  continued.", "Old", "Old", *values[4:]])
                self.assertEqual([x.decision for x in items], [None, "D05"] + [None] * 6)
                self.assertEqual(document_contract.entry(text, key, codes[1]), "[retired] - (D05) Old\ncontinued.")
                with self.assertRaisesRegex(ValueError, "Duplicate entry"):
                    document_contract.active_entries(text.replace(codes[4], codes[0]), key)
                with self.assertRaisesRegex(ValueError, "Not an overview"):
                    document_contract.overview_entries(text, "story.open_points")

    def scaffold(self, language: str, *args: str) -> tuple[subprocess.CompletedProcess[str], Path]:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO-001", "--project-root", str(root),
                                 "--language", language, *args],
                                capture_output=True, text=True, encoding="utf-8")
        return result, root / "_docs/APP-DEMO/APP-DEMO-001/00_overview.md"

    def test_scaffold_marks_the_five_standard_sections_without_placeholder_entries(self) -> None:
        # One English template whatever the language of the text: the header only records that language.
        labels = ("Context", "Objective", "Requirements", "Constraints", "Acceptance criteria")
        for language in ("it", "en"):
            with self.subTest(language=language):
                result, overview = self.scaffold(language, "--title", "Catalogue search")
                self.assertEqual(result.returncode, 0, result.stderr)
                text = overview.read_text(encoding="utf-8")
                self.assertIn(f"\nlanguage: {language}\n", text)
                for key, label in zip(SECTIONS, labels):
                    found = document_contract.section(text, key)
                    self.assertIsNotNone(found, key)
                    self.assertIn(f"## {label}\n", found.group(0))
                for key in ENTRIES:
                    self.assertEqual(document_contract.entries(text, key), [], "no placeholder entries")

    def test_story_title_is_written_in_the_overview_header_only(self) -> None:
        result, overview = self.scaffold("en", "--title", "Catalogue search")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("\ntitle: Catalogue search\n", overview.read_text(encoding="utf-8"))
        for other in ("01_analysis.md", "02_tasklist.md", "03_decision.md", "README.md"):
            self.assertNotIn("\ntitle:", (overview.parent / other).read_text(encoding="utf-8"))

    def test_missing_title_leaves_a_placeholder_and_invalid_titles_are_rejected(self) -> None:
        result, overview = self.scaffold("it")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("\ntitle: To be defined\n", overview.read_text(encoding="utf-8"))
        for invalid in ("   ", "Two\nlines"):
            with self.subTest(title=invalid):
                result, overview = self.scaffold("en", "--title", invalid)
                self.assertEqual(result.returncode, 1)
                self.assertIn("--title must be a single non-empty line", result.stderr)
                self.assertFalse(overview.exists())

    def test_title_lengths_come_from_the_contract(self) -> None:
        limits = document_contract.contract()["metadata"]["story.title"]
        self.assertEqual((limits["recommended_length"], limits["max_length"]), (60, 80))
        self.assertIsNone(document_contract.title_length_warning("x" * 80 + "  "))
        self.assertEqual(document_contract.title_length_warning("x" * 81),
                         "81 characters, over the maximum of 80; aim for 60 or fewer")

    def test_a_long_title_warns_and_the_story_is_still_created(self) -> None:
        result, overview = self.scaffold("en", "--title", "x" * 80)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("warning", result.stderr)
        result, overview = self.scaffold("en", "--title", "x" * 81)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("warning: story title is 81 characters, over the maximum of 80", result.stderr)
        self.assertIn("\ntitle: " + "x" * 81 + "\n", overview.read_text(encoding="utf-8"))

    def test_entries_are_read_by_code_and_duplicates_are_rejected(self) -> None:
        text = ("<!--\ndocument-schema: jumpyspec.document/v1\n-->\n"
                "<!-- jumpyspec:section story.acceptance -->\n## Abnahmekriterien\n\n"
                "- **AC01** Ignore case.\n- **AC03** Keep order.\n- Free note without a code.\n\n"
                "```text\n- **AC09** Example only.\n```\n\n## Other\n\n- **AC04** Outside the section.\n")
        self.assertEqual(document_contract.entries(text, "story.acceptance"), ["AC01", "AC03"])
        with self.assertRaisesRegex(ValueError, "Duplicate entry identifiers in story.acceptance: AC01"):
            document_contract.entries(text.replace("AC03", "AC01"), "story.acceptance")
        self.assertEqual(document_contract.entries(text, "story.requirements"), [])


if __name__ == "__main__":
    unittest.main()
