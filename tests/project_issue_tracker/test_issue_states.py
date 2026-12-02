"""Issue states come from the document contract: the register legend lists the same symbols and labels."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "skills/project-issue-tracker/scripts/scaffold_issues.py"
CONTRACT = json.loads((ROOT / "contracts/documents/v1/assets/document_contract.json").read_text(encoding="utf-8"))
STATES = CONTRACT["enums"]["issue.state"]


class IssueStatesTest(unittest.TestCase):
    def test_contract_lists_the_seven_issue_states(self) -> None:
        self.assertEqual(list(STATES), ["[ ]", "[!]", "[~]", "[>]", "[x]", "[-]", "[a]"])

    def test_register_legend_matches_the_contract(self) -> None:
        for language in ("it", "en"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as temporary:
                (Path(temporary) / "_docs/APP-DEMO").mkdir(parents=True)
                result = subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO", "--project-root", temporary,
                                         "--language", language, "--author", "Tester"],
                                        capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(result.returncode, 0, result.stderr)
                text = (Path(temporary) / "_docs/APP-DEMO/_issues/00_issues.md").read_text(encoding="utf-8")
                legend = re.findall(r"(?m)^\| `(\[.\])` \| ([^|]+?) \|", text)
                self.assertEqual(legend, [(state, label) for state, label in STATES.items()])


if __name__ == "__main__":
    unittest.main()
