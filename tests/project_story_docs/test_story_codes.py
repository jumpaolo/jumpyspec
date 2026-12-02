"""Story codes: free project codes, 3 or 4 digits, next free number, optional area level."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "skills/project-story-docs/scripts/scaffold_story_docs.py"


def scaffold(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-B", str(SCRIPT), *args, "--language", "en"],
                          capture_output=True, text=True, encoding="utf-8")


class StoryCodesTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_project_codes_follow_no_naming_convention(self) -> None:
        for story in ("MYPREFIX-BILLING2-001", "APP-0042", "A-B-C-1234"):
            with self.subTest(story=story):
                result = scaffold(story, "--project-root", str(self.root))
                self.assertEqual(result.returncode, 0, result.stderr)
                project = story.rsplit("-", 1)[0]
                self.assertTrue((self.root / "_docs" / project / story / "00_overview.md").is_file())
        for story in ("app-001", "APP_X-001", "APP-01", "APP-12345", "TD-0001", "ISS-0001"):
            with self.subTest(story=story):
                result = scaffold(story, "--project-root", str(self.root))
                self.assertEqual(result.returncode, 1)
                self.assertIn("Invalid story code", result.stderr)

    def test_next_takes_one_more_than_folders_archive_and_planning(self) -> None:
        docs = self.root / "_docs/APP"
        (docs / "APP-003").mkdir(parents=True)
        (docs / "APP-BE-009").mkdir()
        (docs / "_archive/stories/APP-007").mkdir(parents=True)
        (docs / "planning.md").write_text("| [x] | APP-008 | Row only | APP-BE-020 |\n", encoding="utf-8")
        result = scaffold("--next", "--project-code", "APP", "--project-root", str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("story APP-009", result.stdout)
        self.assertTrue((docs / "APP-009/00_overview.md").is_file())
        first = scaffold("--next", "--project-code", "NEW", "--project-root", str(self.root))
        self.assertIn("story NEW-001", first.stdout)

    def test_next_requires_a_project_code_and_no_story_code(self) -> None:
        for args in (("--next",), ("APP-001", "--next", "--project-code", "APP"), ()):
            with self.subTest(args=args):
                result = scaffold(*args, "--project-root", str(self.root))
                self.assertEqual(result.returncode, 1)
                self.assertFalse((self.root / "_docs").exists())

    def test_docs_root_creates_the_story_inside_an_area(self) -> None:
        area = self.root / "_docs/ACME"
        result = scaffold("ACME-WEB-001", "--docs-root", str(area))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((area / "ACME-WEB/ACME-WEB-001/00_overview.md").is_file())
        self.assertFalse((self.root / "_docs/ACME-WEB").exists())
        result = scaffold("--next", "--project-code", "ACME-WEB", "--docs-root", str(area))
        self.assertIn("story ACME-WEB-002", result.stdout)

    def test_planning_registers_four_digit_stories(self) -> None:
        for story in ("APP-999", "APP-1000"):
            self.assertEqual(scaffold(story, "--project-root", str(self.root), "--title", story).returncode, 0)
        planning = ROOT / "skills/project-story-planning/scripts/update_planning.py"
        result = subprocess.run([sys.executable, "-B", str(planning), "APP", "--project-root", str(self.root)],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (self.root / "_docs/APP/planning.md").read_text(encoding="utf-8")
        self.assertIn("| [ ] | APP-999 | APP-999 | - |", text)
        self.assertIn("| [ ] | APP-1000 | APP-1000 | - |", text)
        self.assertIn("story APP-1001", scaffold("--next", "--project-code", "APP", "--project-root", str(self.root)).stdout)

    def test_debt_and_issue_codes_are_never_read_as_stories(self) -> None:
        sys.path.insert(0, str(ROOT / "skills/project-story-planning/scripts"))
        try:
            import update_planning
            import manage_execution_plan
        finally:
            sys.path.pop(0)
        text = "requires(APP-0042.F01) after TD-0059 and ISS-0001; APP-001"
        self.assertEqual([m[1] for m in manage_execution_plan.REF.finditer(text)], ["APP-0042", "APP-001"])
        self.assertIsNone(update_planning.STORY_DIR_RE.match("TD-0059"))
        self.assertIsNotNone(update_planning.STORY_DIR_RE.match("TD-001"))


if __name__ == "__main__":
    unittest.main()
