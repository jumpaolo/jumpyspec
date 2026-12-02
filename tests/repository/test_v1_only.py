"""Only v1 documents are read, and only through their markers: labels never carry structure."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[2]
SKILLS = ROOT / "skills"
PLANNING = SKILLS / "project-story-planning/scripts"
sys.path.insert(0, str(PLANNING))

import document_contract  # noqa: E402
import manage_execution_plan  # noqa: E402

V1 = "<!--\nlanguage: it\ndocument-schema: jumpyspec.document/v1\n-->\n"
OLD_TASKLIST = ("# Tasklist\n\n## Fase 01 (F01) - Lavoro\n\n| Status | Task | Description | Depends On | Commit |\n"
                "| --- | --- | --- | --- | --- |\n| [x] | F01T01 | Fatto | - | - |\n")


class ReadersTest(unittest.TestCase):
    def test_documents_without_schema_are_not_managed(self) -> None:
        text = "# Overview\n\n## Obiettivo\n\nTesto.\n\n- **Stato**: `[ ]` Da fare\n\n" + OLD_TASKLIST
        for read in (lambda: document_contract.section(text, "story.objective"),
                     lambda: document_contract.table_indices(text, "story.tasks.F01"),
                     lambda: document_contract.state_fields(text),
                     lambda: document_contract.tasks(text)):
            with self.assertRaisesRegex(ValueError, "not managed"):
                read()

    def test_visible_labels_never_identify_structure_in_v1_documents(self) -> None:
        text = V1 + "## Obiettivo\n\nTesto.\n\n" + OLD_TASKLIST
        self.assertIsNone(document_contract.section(text, "story.objective"))
        self.assertEqual(document_contract.tasks(text), [])

    def test_language_comes_only_from_the_header(self) -> None:
        self.assertEqual(document_contract.detect_language(V1 + "## Objective\n"), "it")
        self.assertIsNone(document_contract.detect_language("<!--\ndocument-schema: jumpyspec.document/v1\n-->\n"
                                                            "## Obiettivo\n\n## Convenzione stato\n"))

    def test_plan_operations_are_the_stable_tokens_only(self) -> None:
        text = "requires(APP-001.F01); richiede(APP-002); coordinates(APP-003); coordina(APP-004)"
        self.assertEqual(document_contract.typed_references(text),
                         [("requires", "APP-001.F01"), ("coordinates", "APP-003")])

    def test_plan_state_cells_start_with_a_symbol(self) -> None:
        self.assertEqual(manage_execution_plan.state("`[s]` Sospesa"), "[s]")
        with self.assertRaisesRegex(ValueError, "must start with a story state symbol"):
            manage_execution_plan.state("Sospesa")
        self.assertEqual(manage_execution_plan.sync_state("[ ] Pending", "[~]"), "[~] In progress")
        self.assertEqual(manage_execution_plan.sync_state("`[ ]`", "[~]"), "`[~]`")
        self.assertEqual(manage_execution_plan.sync_state("`[ ]` Da fare", "[s]"), "`[s]` Suspended (standby)")


class ScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.docs = self.root / "_docs/APP-DEMO"
        self.story = self.docs / "APP-DEMO-001"
        self.story.mkdir(parents=True)
        (self.story / "00_overview.md").write_text(
            V1 + "# Overview\n\n<!-- jumpyspec:section story.objective -->\n## Obiettivo\n\nRicerca.\n", encoding="utf-8")
        self.tasklist = self.story / "02_tasklist.md"
        self.tasklist.write_text(OLD_TASKLIST, encoding="utf-8")

    def test_planning_reports_a_story_not_managed_and_keeps_its_row(self) -> None:
        planning = self.docs / "planning.md"
        planning.write_text(V1 + "# Planning\n\n<!-- jumpyspec:table story.register state,story,description,dependencies -->\n"
                            "| Stato | Storia | Descrizione | Dipendenze |\n| --- | --- | --- | --- |\n"
                            "| [~] | APP-DEMO-001 | Ricerca | - |\n", encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(PLANNING / "update_planning.py"), "APP-DEMO",
                                 "--project-root", str(self.root)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("APP-DEMO-001: invalid tasklist structure (Document not managed", result.stderr)
        self.assertIn("| [~] | APP-DEMO-001 | Ricerca | - |", planning.read_text(encoding="utf-8"))

    def test_delivery_refuses_a_tasklist_not_managed(self) -> None:
        result = subprocess.run([sys.executable, "-B", str(SKILLS / "project-story-delivery/scripts/update_tasklist_status.py"),
                                 str(self.tasklist), "F01T01", "--status", "todo"],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not managed", result.stderr)
        self.assertEqual(self.tasklist.read_text(encoding="utf-8"), OLD_TASKLIST)

    def test_execution_plan_prefix_is_free_text(self) -> None:
        self.tasklist.write_text(V1 + "<!-- jumpyspec:table story.tasks.F01 state,task,description,dependencies,commits -->\n"
                                 + OLD_TASKLIST.split("\n\n", 2)[2].replace("[x]", "[~]"), encoding="utf-8")
        (self.docs / "planning.md").write_text(
            V1 + "# Planning\n\n[Piano](execution_plan.md)\n\n"
            "<!-- jumpyspec:table story.register state,story,description,dependencies -->\n"
            "| Stato | Storia | Descrizione | Dipendenze |\n| --- | --- | --- | --- |\n| [~] | APP-DEMO-001 | Ricerca | - |\n",
            encoding="utf-8")
        (self.docs / "execution_plan.md").write_text(
            "<!--\nfile: execution_plan.md\ndate: 2026-01-01\nauthor: PO\nupdated: 2026-01-02T10:00:00+01:00\n"
            "updated_by: PO\nlanguage: it\ndocument-schema: jumpyspec.document/v1\ndescription: Piano\n-->\n"
            "# Piano\n\nRegistro delle storie: [planning](planning.md).\n\n"
            "- **Priorita:** ordine delle prossime consegne.\nNote libere in qualunque lingua.\n\n"
            "<!-- jumpyspec:table plan.order priority,story,state,delivery,conditions -->\n"
            "| P | Storia | Stato | Consegna | Condizioni |\n| --- | --- | --- | --- | --- |\n"
            "| 1 | APP-DEMO-001 | `[~]` In corso | Ricerca | richiede(APP-DEMO-001) e testo libero |\n", encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(PLANNING / "manage_execution_plan.py"), "APP-DEMO",
                                 "--project-root", str(self.root), "--mode", "validate"],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
