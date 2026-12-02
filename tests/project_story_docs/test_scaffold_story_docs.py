from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (
    Path(__file__).parents[2]
    / "skills"
    / "project-story-docs"
    / "scripts"
    / "scaffold_story_docs.py"
)

REQUIRED_FILES = {
    "00_overview.md",
    "01_analysis.md",
    "02_tasklist.md",
    "03_decision.md",
    "README.md",
}


class ScaffoldStoryDocsTest(unittest.TestCase):
    def run_script(
        self,
        project_root: Path,
        *args: str,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "PRJ-DV-001",
                "--project-root",
                str(project_root),
                "--language", "it",
                *args,
            ],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_standard_scaffold_excludes_optional_design(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            result = self.run_script(project_root)
            story_dir = project_root / "_docs" / "PRJ-DV" / "PRJ-DV-001"

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                {path.name for path in story_dir.iterdir()},
                REQUIRED_FILES,
            )
            self.assertFalse((story_dir / "04_design.md").exists())

    def test_with_design_adds_design_without_overwriting_existing_docs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            first_result = self.run_script(project_root)
            story_dir = project_root / "_docs" / "PRJ-DV" / "PRJ-DV-001"
            overview = story_dir / "00_overview.md"
            preserved_content = "Contenuto esistente da preservare.\n"

            self.assertEqual(first_result.returncode, 0, first_result.stderr)
            overview.write_text(preserved_content, encoding="utf-8")

            second_result = self.run_script(
                project_root,
                "--author",
                "Test Author",
                "--with-design",
            )
            design = story_dir / "04_design.md"

            self.assertEqual(second_result.returncode, 0, second_result.stderr)
            self.assertEqual(overview.read_text(encoding="utf-8"), preserved_content)
            self.assertTrue(design.exists())

            design_content = design.read_text(encoding="utf-8")
            self.assertIn("file: 04_design.md", design_content)
            self.assertIn("story: PRJ-DV-001", design_content)
            self.assertIn("author: Test Author", design_content)
            self.assertIn("# PRJ-DV-001 - Design", design_content)
            self.assertIn("## Implementation flow", design_content)


if __name__ == "__main__":
    unittest.main()
