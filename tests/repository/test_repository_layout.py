"""Each skill works on its own: its helper scripts run from a copy without the repository tools."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPOSITORY = Path(__file__).parents[2]


class RepositoryLayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.working = self.root / "unrelated working directory"
        self.working.mkdir()

    def test_skill_cli_resources_work_when_copied_without_repository_tools(self) -> None:
        isolated = self.root / "isolated skills"
        for skill in sorted((REPOSITORY / "skills").iterdir()):
            if not (skill / "SKILL.md").is_file():
                continue
            copied = isolated / skill.name
            shutil.copytree(skill, copied,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
            for script in sorted((copied / "scripts").rglob("*.py")):
                if '__name__ == "__main__"' not in script.read_text(encoding="utf-8"):
                    continue
                with self.subTest(skill=skill.name, script=script.name):
                    result = subprocess.run(
                        [sys.executable, "-B", str(script), "--help"],
                        cwd=self.working, check=False, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("usage:", result.stdout.lower())


if __name__ == "__main__":
    unittest.main()
