"""Planning rows take the story title as short description; the legend comes from the contract."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[2]
SKILLS = ROOT / "skills"
CONTRACT = json.loads((ROOT / "contracts/documents/v1/assets/document_contract.json").read_text(encoding="utf-8"))


class PlanningTitleTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.planning = self.root / "_docs/APP-DEMO/planning.md"

    def run_skill(self, skill: str, script: str, *args: str) -> str:
        result = subprocess.run([sys.executable, "-B", str(SKILLS / skill / "scripts" / script), *args,
                                 "--project-root", str(self.root)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stderr

    def scaffold(self, story: str, language: str, *args: str) -> None:
        self.run_skill("project-story-docs", "scaffold_story_docs.py", story, "--language", language, *args)

    def sync(self) -> str:
        self.stderr = self.run_skill("project-story-planning", "update_planning.py", "APP-DEMO")
        return self.planning.read_text(encoding="utf-8")

    def test_new_rows_use_the_title_and_fall_back_to_the_objective(self) -> None:
        self.scaffold("APP-DEMO-001", "it", "--title", "Ricerca nel catalogo")
        self.scaffold("APP-DEMO-002", "it")
        text = self.sync()
        self.assertIn("| [ ] | APP-DEMO-001 | Ricerca nel catalogo | - |", text)
        self.assertIn("| [ ] | APP-DEMO-002 | Describe the expected outcome. | - |", text)

    def test_existing_descriptions_are_preserved_when_the_title_changes(self) -> None:
        self.scaffold("APP-DEMO-001", "en", "--title", "Catalogue search")
        self.sync()
        overview = self.root / "_docs/APP-DEMO/APP-DEMO-001/00_overview.md"
        overview.write_text(overview.read_text(encoding="utf-8").replace("title: Catalogue search", "title: Renamed"),
                            encoding="utf-8")
        text = self.sync()
        self.assertIn("| [ ] | APP-DEMO-001 | Catalogue search | - |", text)
        self.assertNotIn("Renamed", text)

    def test_missing_titles_and_long_descriptions_warn_without_changing_rows(self) -> None:
        self.scaffold("APP-DEMO-001", "en", "--title", "Catalogue search")
        self.sync()
        self.assertNotIn("warning", self.stderr)
        self.scaffold("APP-DEMO-002", "en")
        self.scaffold("APP-DEMO-003", "en", "--title", "y" * 81)
        self.sync()
        self.assertIn("warning: APP-DEMO-002: the overview has no title; the short description is taken from the "
                      "objective", self.stderr)
        self.assertIn("warning: APP-DEMO-003: short description is 81 characters", self.stderr)
        self.assertNotIn("APP-DEMO-001", self.stderr)
        long_row = "| [ ] | APP-DEMO-001 | " + "z" * 90 + " | - |"
        self.planning.write_text(self.planning.read_text(encoding="utf-8").replace(
            "| [ ] | APP-DEMO-001 | Catalogue search | - |", long_row), encoding="utf-8")
        text = self.sync()
        self.assertIn(long_row, text)
        self.assertIn("warning: APP-DEMO-001: short description is 90 characters", self.stderr)
        self.assertNotIn("APP-DEMO-002: the overview has no title", self.stderr, "existing rows keep their text")

    def test_legend_lists_the_contract_story_states(self) -> None:
        for language in ("it", "en"):
            with self.subTest(language=language):
                self.planning.unlink(missing_ok=True)
                self.scaffold("APP-DEMO-001", language, "--force")
                text = self.sync()
                labels = dict(CONTRACT["enums"]["story.state"])
                labels["[e]"] = CONTRACT["messages"]["story.evergreen"]
                legend = "\n".join(f"- {key} {value}" for key, value in labels.items())
                self.assertIn("\n\n" + legend + "\n\n", text)
                self.assertNotIn("{story_states}", text)


if __name__ == "__main__":
    unittest.main()
