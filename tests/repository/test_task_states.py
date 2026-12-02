"""Task states come from the document contract: legend, planning and delivery agree."""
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
STATES = CONTRACT["enums"]["task.state"]


def evaluate(skill: str, expression: str, *imports: str) -> object:
    """Evaluate an expression with one skill's scripts on the path, in its own interpreter."""
    code = (f"import json, sys; sys.path.insert(0, {str(SKILLS / skill / 'scripts')!r}); "
            + "".join(f"import {name}; " for name in imports) + f"print(json.dumps({expression}))")
    result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


class TaskStatesTest(unittest.TestCase):
    def test_contract_lists_the_six_task_states(self) -> None:
        self.assertEqual(list(STATES), ["[ ]", "[~]", "[x]", "[>]", "[-]", "[!]"])
        for label in STATES.values():
            self.assertIsInstance(label, str, "one label per state, in the contract's labels_language")

    def test_scaffold_legend_is_generated_from_the_contract(self) -> None:
        for language in ("it", "en"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as temporary:
                result = subprocess.run([sys.executable, "-B", str(SKILLS / "project-story-docs/scripts/scaffold_story_docs.py"),
                                         "APP-DEMO-001", "--project-root", temporary, "--language", language],
                                        capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(result.returncode, 0, result.stderr)
                text = (Path(temporary) / "_docs/APP-DEMO/APP-DEMO-001/02_tasklist.md").read_text(encoding="utf-8")
                legend = "\n".join(f"- {state} {label}" for state, label in STATES.items())
                self.assertIn("\n\n" + legend + "\n\n", text)
                self.assertNotIn("{task_states}", text)

    def test_planning_and_delivery_use_the_contract_states(self) -> None:
        self.assertEqual(evaluate("project-story-planning", "list(update_planning.TASK_STATES)", "update_planning"),
                         list(STATES))
        active = evaluate("project-story-planning", "sorted(update_planning.ACTIVE_TASK_STATUSES)", "update_planning")
        self.assertEqual(active, sorted(set(STATES) - {"[ ]"}))
        # The delivery command options must cover every state of the contract.
        delivery = evaluate("project-story-delivery", "list(update_tasklist_status.STATUS_MAP.values())",
                            "update_tasklist_status")
        self.assertEqual(sorted(delivery), sorted(STATES))

    def test_planning_reads_every_task_state_from_a_tasklist(self) -> None:
        rows = ("<!--\ndocument-schema: jumpyspec.document/v1\n-->\n"
                "<!-- jumpyspec:table story.tasks.F01 state,task,description,dependencies,commits -->\n"
                "| Status | Task | Description | Depends On | Commit |\n| --- | --- | --- | --- | --- |\n"
                + "".join(f"| {state} | F01T0{i} | Task | - | - |\n" for i, state in enumerate(STATES, 1)))
        found = evaluate("project-story-planning", f"update_planning.extract_task_statuses({rows!r})", "update_planning")
        self.assertEqual(found, list(STATES))

    def test_phase_state_separates_resolved_scope_from_delivered_capability(self) -> None:
        phase_state = lambda states: evaluate("project-story-planning", f"document_contract.phase_state({states!r})",
                                              "document_contract")
        self.assertEqual(phase_state(["[ ]", "[ ]"]), ["todo", False])
        self.assertEqual(phase_state(["[x]", "[ ]"]), ["in_progress", False])
        self.assertEqual(phase_state(["[!]", "[ ]"]), ["in_progress", False])
        self.assertEqual(phase_state(["[x]", "[>]", "[-]"]), ["resolved", False])
        self.assertEqual(phase_state(["[x]", "[x]"]), ["resolved", True])
        self.assertEqual(phase_state([]), [None, False])


if __name__ == "__main__":
    unittest.main()
