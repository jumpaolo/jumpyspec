"""Tasks are read from the marked task tables: the structure is validated, codes and text are free."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[2]
SKILLS = ROOT / "skills"
sys.path.insert(0, str(ROOT / "contracts/documents/v1/scripts"))

import document_contract  # noqa: E402

TABLE = "<!-- jumpyspec:table story.tasks.{phase} state,task,description,dependencies,commits -->\n"
HEADER = "| Zustand | Aufgabe | Beschreibung | Abhängig von | Commit |\n| --- | --- | --- | --- | --- |\n"


def tasklist(*rows: str, phase: str = "F01", extra: str = "") -> str:
    return ("<!--\nlanguage: de\ndocument-schema: jumpyspec.document/v1\n-->\n# Aufgaben\n\n"
            f"<!-- jumpyspec:section story.phase.{phase} -->\n## Anmeldung\n\n"
            + TABLE.format(phase=phase) + HEADER + "".join(row + "\n" for row in rows) + extra)


FREE = tasklist("| [x] | LOGIN-1 | Formular a \\| b | - | [abc1234] |",
                "| [~] | Schritt zwei | Prüfung | LOGIN-1, APP-DEMO-002 | - |",
                extra="\n## Notizen\n\n| [ ] | F09T09 | Keine markierte Tabelle | - | - |\n")


def run(skill: str, script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-B", str(SKILLS / skill / "scripts" / script), *args],
                          capture_output=True, text=True, encoding="utf-8")


class TaskReaderTest(unittest.TestCase):
    def test_free_codes_and_labels_are_read_from_marked_tables_only(self) -> None:
        found = document_contract.tasks(FREE)
        self.assertEqual([(t["phase"], t["code"], t["state"]) for t in found],
                         [("F01", "LOGIN-1", "[x]"), ("F01", "Schritt zwei", "[~]")])
        self.assertEqual(found[0]["commits"], "[abc1234]")
        self.assertEqual(found[1]["dependencies"], "LOGIN-1, APP-DEMO-002")

    def test_invalid_structures_are_rejected(self) -> None:
        cases = {
            "Unknown task state": tasklist("| done | LOGIN-1 | Text | - | - |"),
            "Task without a code": tasklist("| [ ] |  | Text | - | - |"),
            "Invalid column count": tasklist("| [ ] | LOGIN-1 | Text | - |"),
            "Duplicate task codes": tasklist("| [ ] | LOGIN-1 | A | - | - |", "| [x] | LOGIN-1 | B | - | - |"),
            "Invalid table separator": tasklist("| [ ] | LOGIN-1 | A | - | - |").replace("| --- | --- | --- | --- | --- |",
                                                                                        "| [x] | X | Y | - | - |"),
        }
        for message, text in cases.items():
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                document_contract.tasks(text)


class TaskConsumersTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.story = self.root / "_docs/APP-DEMO/APP-DEMO-001"
        self.story.mkdir(parents=True)
        (self.story / "00_overview.md").write_text(
            "<!--\nlanguage: de\ndocument-schema: jumpyspec.document/v1\n-->\n# Übersicht\n\n"
            "<!-- jumpyspec:section story.objective -->\n## Ziel\n\nAnmeldung.\n", encoding="utf-8")
        self.tasklist = self.story / "02_tasklist.md"

    def planning(self) -> str:
        result = run("project-story-planning", "update_planning.py", "APP-DEMO", "--project-root", str(self.root),
                     "--language", "en")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.stderr = result.stderr
        return (self.root / "_docs/APP-DEMO/planning.md").read_text(encoding="utf-8")

    def test_planning_aggregates_free_codes_and_their_story_dependencies(self) -> None:
        self.tasklist.write_text(FREE, encoding="utf-8")
        self.assertIn("| [~] | APP-DEMO-001 | Anmeldung. | APP-DEMO-002 |", self.planning())
        self.tasklist.write_text(FREE.replace("| [~] | Schritt zwei", "| [x] | Schritt zwei"), encoding="utf-8")
        self.assertIn("| [x] | APP-DEMO-001 |", self.planning(), "the unmarked [ ] row is not a task")

    def test_planning_keeps_the_existing_state_when_the_structure_is_invalid(self) -> None:
        self.tasklist.write_text(FREE, encoding="utf-8")
        self.planning()
        self.tasklist.write_text(FREE.replace("| [x] | LOGIN-1", "| fertig | LOGIN-1"), encoding="utf-8")
        self.assertIn("| [~] | APP-DEMO-001 |", self.planning())
        self.assertIn("APP-DEMO-001: invalid tasklist structure", self.stderr)

    def test_delivery_updates_a_free_code_inside_the_marked_table(self) -> None:
        self.tasklist.write_text(FREE, encoding="utf-8")
        result = run("project-story-delivery", "update_tasklist_status.py", str(self.tasklist), "Schritt zwei",
                     "--status", "done", "--add-commit", "def5678")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.tasklist.read_text(encoding="utf-8"), FREE.replace(
            "| [~] | Schritt zwei | Prüfung | LOGIN-1, APP-DEMO-002 | - |",
            "| [x] | Schritt zwei | Prüfung | LOGIN-1, APP-DEMO-002 | [def5678] |"))

    def test_delivery_leaves_unmarked_rows_and_invalid_tasklists_alone(self) -> None:
        self.tasklist.write_text(FREE, encoding="utf-8")
        result = run("project-story-delivery", "update_tasklist_status.py", str(self.tasklist), "F09T09",
                     "--status", "done")
        self.assertEqual(result.returncode, 1)
        self.assertIn("task F09T09 not found", result.stderr)
        broken = FREE.replace("| [x] | LOGIN-1", "| fertig | LOGIN-1")
        self.tasklist.write_text(broken, encoding="utf-8")
        result = run("project-story-delivery", "update_tasklist_status.py", str(self.tasklist), "LOGIN-1",
                     "--status", "done")
        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid tasklist structure", result.stderr)
        self.assertEqual(self.tasklist.read_text(encoding="utf-8"), broken)

    def test_execution_plan_phase_prerequisites_follow_the_marked_table(self) -> None:
        self.tasklist.write_text(FREE.replace("| [~] | Schritt zwei", "| [x] | Schritt zwei"), encoding="utf-8")
        code = ("import json, sys; sys.path.insert(0, sys.argv[1]); import manage_execution_plan as m; "
                "from pathlib import Path; docs = Path(sys.argv[2]); "
                "print(json.dumps([m.verify_reference(docs, r)[2] for r in sys.argv[3:]]))")
        result = subprocess.run([sys.executable, "-B", "-c", code, str(SKILLS / "project-story-planning/scripts"),
                                 str(self.root / "_docs/APP-DEMO"), "APP-DEMO-001.F01"],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "[true]")


if __name__ == "__main__":
    unittest.main()
