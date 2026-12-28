"""Decision records: marker, code, subsections, stable state value and who decided."""
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).parents[2] / "skills" / "project-story-docs"
SCRIPT = SKILL / "scripts" / "scaffold_story_docs.py"
sys.path.insert(0, str(SKILL / "scripts"))

import document_contract  # noqa: E402

LOG = """<!--
document-schema: jumpyspec.document/v1
-->
# APP-DEMO-001 - Entscheidungen

<!-- 2026-01-01 10:00:00 -->
<!-- jumpyspec:entry decision.D01 -->
## Entscheidung 01 - Erste Wahl

<!-- jumpyspec:field decision.D01.state -->
- **Status**: [superseded] - Ersetzt durch D02
<!-- jumpyspec:field decision.D01.decided_by -->
- **Entschieden von**: Codex

<!-- jumpyspec:section decision.D01.context -->
### Kontext

Alter Kontext.

<!-- jumpyspec:section decision.D01.choice -->
### Beschluss

Erste Wahl.

### Notizen

Freie Notiz.

<!-- 2026-01-02 10:00:00 -->
<!-- jumpyspec:entry decision.D02 -->
## Entscheidung 02 - Zweite Wahl

<!-- jumpyspec:field decision.D02.state -->
- **Status**: [active] - Aktiv
<!-- jumpyspec:field decision.D02.decided_by -->
- **Entschieden von**: PO

<!-- jumpyspec:section decision.D02.choice -->
### Beschluss

Zweite Wahl.

```text
<!-- jumpyspec:entry decision.D09 -->
## Example only
```
"""


class DecisionRecordsTest(unittest.TestCase):
    def scaffold(self, language: str) -> str:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO-001", "--project-root", str(root),
                                 "--language", language], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return (root / "_docs/APP-DEMO/APP-DEMO-001/03_decision.md").read_text(encoding="utf-8")

    def test_scaffold_writes_a_log_without_placeholder_decisions(self) -> None:
        for language, title in (("it", "# APP-DEMO-001 - "), ("en", "# APP-DEMO-001 - ")):
            with self.subTest(language=language):
                text = self.scaffold(language)
                self.assertEqual(document_contract.records(text), [], "no placeholder decision")
                self.assertIn("document-schema: jumpyspec.document/v1", text)
                self.assertTrue(text.rstrip("\n").splitlines()[-1].startswith(title))
                self.assertNotIn("YYYY-MM-DD", text)

    def test_records_are_read_by_code_whatever_the_labels(self) -> None:
        self.assertEqual(document_contract.records(LOG), ["D01", "D02"])
        self.assertEqual(document_contract.record_section(LOG, "D01", "choice"), "Erste Wahl.")
        self.assertEqual(document_contract.record_section(LOG, "D01", "context"), "Alter Kontext.")
        self.assertIsNone(document_contract.record_section(LOG, "D01", "impact"))
        self.assertIsNone(document_contract.record_section(LOG, "D02", "context"))
        self.assertEqual(document_contract.record_field(LOG, "D01", "decided_by"), "Codex")
        self.assertEqual(document_contract.decision_state(document_contract.record_field(LOG, "D01", "state")),
                         ("superseded", "D02"))
        self.assertEqual(document_contract.decision_state("[active] - Active"), ("active", None))
        self.assertEqual(document_contract.decision_state("[revoked] - Revocata"), ("revoked", None))

    def test_next_timestamp_is_not_part_of_the_previous_section(self) -> None:
        body = "Freie Notiz.\n\n<!-- 2026-01-01 11:00:00 -->\nNotiz."
        text = LOG.replace("### Notizen\n\nFreie Notiz.", body)
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=newline):
                value = document_contract.record_section(text.replace("\n", newline), "D01", "choice")
                self.assertEqual(value, ("Erste Wahl.\n\n" + body).replace("\n", newline))

    def test_invalid_records_and_states_are_rejected(self) -> None:
        duplicate = LOG.replace("decision.D02 -->", "decision.D01 -->", 1)
        with self.assertRaisesRegex(ValueError, "Duplicate record identifiers: decision.D01"):
            document_contract.records(duplicate)
        without_heading = LOG.replace("## Entscheidung 02 - Zweite Wahl", "Zweite Wahl")
        with self.assertRaisesRegex(ValueError, "does not identify a valid entry"):
            document_contract.records(without_heading)
        with self.assertRaisesRegex(ValueError, "without a decision ID"):
            document_contract.decision_state("[superseded] - Superseded by")
        for label in ("Active", "Attiva", "[maybe] - Maybe"):
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "Unknown decision.state value"):
                document_contract.decision_state(label)

    def test_decision_codes_follow_the_contract_prefix(self) -> None:
        prefix = document_contract.contract()["records"]["decision"]["prefix"]
        self.assertEqual(prefix, "D")
        self.assertTrue(all(re.fullmatch(r"D\d{2,}", code) for code in document_contract.records(LOG)))


if __name__ == "__main__":
    unittest.main()
