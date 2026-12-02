"""Debt states come from the document contract: the register legend lists the same symbols and labels."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "skills/project-tech-debt/scripts/scaffold_tech_debt.py"
CONTRACT = json.loads((ROOT / "contracts/documents/v1/assets/document_contract.json").read_text(encoding="utf-8"))
STATES = CONTRACT["enums"]["debt.state"]


class DebtStatesTest(unittest.TestCase):
    def test_contract_lists_the_six_debt_states(self) -> None:
        self.assertEqual(list(STATES), ["[ ]", "[~]", "[>]", "[x]", "[a]", "[e]"])

    def test_promoted_debt_keeps_its_row_and_its_identifier(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "_docs/APP-DEMO").mkdir(parents=True)
            run = lambda *args: subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO", "--project-root", temporary,
                                                "--language", "it", "--author", "Tester", *args],
                                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(run().returncode, 0)
            register = root / "_docs/APP-DEMO/_tech_debt/00_tech_debt.md"
            promoted = "| [>] | TD-0007 | API | Promosso a storia, solo registro | [medium] - Media | APP-DEMO-002 | - |\n"
            register.write_text(register.read_text(encoding="utf-8") + promoted, encoding="utf-8")
            result = run("--add", "--area", "API", "--description", "Nuovo")
            self.assertEqual(result.returncode, 0, result.stderr)
            text = register.read_text(encoding="utf-8")
            self.assertIn(promoted, text, "the promoted row stays as it is")
            self.assertIn("| [ ] | TD-0008 |", text, "the promoted registry-only ID stays reserved")
            self.assertIn("changing the state to `[>]`", text)

    def test_register_legend_matches_the_contract(self) -> None:
        for language in ("it", "en"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as temporary:
                (Path(temporary) / "_docs/APP-DEMO").mkdir(parents=True)
                result = subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO", "--project-root", temporary,
                                         "--language", language, "--author", "Tester"],
                                        capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(result.returncode, 0, result.stderr)
                text = (Path(temporary) / "_docs/APP-DEMO/_tech_debt/00_tech_debt.md").read_text(encoding="utf-8")
                legend = re.findall(r"(?m)^- (\[.\]) (.+)$", text)
                self.assertEqual([state for state, _ in legend], list(STATES))
                for state, label in legend:
                    # The legend may explain a state further, e.g. where archived details go.
                    self.assertTrue(label.startswith(STATES[state]), (state, label))


if __name__ == "__main__":
    unittest.main()
