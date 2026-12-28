"""Decision writer: JSON input, v1 output and safe append behavior."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).parents[2] / "skills/project-story-docs/scripts"
sys.path.insert(0, str(SCRIPTS))

import add_decision  # noqa: E402
import document_contract as contract  # noqa: E402

INPUT = {
    "title": "Città e quartieri",
    "decided_by": "PO",
    "context": "L'utente cerca **città**.\n\n- Roma\n- Torino",
    "choice": 'Usare "nome" e `area`.\n\n#### Esempio\n\n```text\n## Note\n<!-- jumpyspec:entry decision.D99 -->\n```',
    "impact": "Meno risultati duplicati.\nPiù precisione.",
}


class DecisionInputTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "decision input.json"

    def test_utf8_multiline(self):
        self.path.write_text(json.dumps(INPUT, ensure_ascii=False), encoding="utf-8-sig")
        self.assertEqual(add_decision.read_input(self.path), INPUT)

    def test_invalid_inputs(self):
        for raw in (b"{", b"[]", b"null", b"\xff", b'{"choice": "one", "choice": "two"}'):
            with self.subTest(raw=raw):
                self.path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    add_decision.read_input(self.path)
        for key in INPUT:
            for value in (None, 42, False, [], {}, "  \n", ""):
                with self.subTest(key=key, value=value):
                    self.path.write_text(json.dumps({**INPUT, key: value}), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, key):
                        add_decision.read_input(self.path)

    def test_rejects_missing_extra_and_structural_fields(self):
        for key in INPUT:
            self.path.write_text(json.dumps({k: v for k, v in INPUT.items() if k != key}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, key):
                add_decision.read_input(self.path)
        for key, value in (
            ("state", "revoked"), ("code", "D14"), ("date", "today"), ("typo", "text"),
            ("title", "Two\nlines"), ("decided_by", "PO\rAgent"),
            ("context", "Text\n## Other"), ("choice", "### Heading"),
            ("impact", "<!-- jumpyspec:section decision.D01.context -->"),
            ("impact", "  <!--jumpyspec:entry decision.D12 -->"),
            ("impact", "~~~text\nstill inside"),
        ):
            with self.subTest(key=key, value=value):
                self.path.write_text(json.dumps({**INPUT, key: value}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, key):
                    add_decision.read_input(self.path)


class AddDecisionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "example project"
        self.scripts = self.root / "isolated skill" / "scripts"
        shutil.copytree(SCRIPTS.parent, self.scripts.parent, ignore=shutil.ignore_patterns("__pycache__"))
        self.payload = self.root / "one decision.json"
        self.payload.write_text(json.dumps(INPUT, ensure_ascii=False), encoding="utf-8")
        self.roots = ["--project-root", str(self.project)]
        self.log = self.project / "_docs/APP-DEMO/APP-DEMO-001/03_decision.md"
        self.cli("scaffold_story_docs.py", "--language", "it")

    def cli(self, name, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-B", "-S", str(self.scripts / name), "APP-DEMO-001", *self.roots, *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def snapshot(self):
        return {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.project.rglob("*") if p.is_file()}

    def reject(self):
        before = self.snapshot()
        result = self.cli("add_decision.py", "--input", str(self.payload), success=False)
        self.assertIn("error:", result.stderr)
        self.assertEqual(before, self.snapshot())

    def append(self, code):
        before = self.log.read_bytes()
        result = self.cli("add_decision.py", "--input", str(self.payload))
        self.assertIn(code, result.stdout)
        self.assertTrue(self.log.read_bytes().startswith(before))

    def test_three_appends_round_trip_all_fields_and_sections(self):
        for code in ("D01", "D02", "D03"):
            self.append(code)
        text = self.log.read_text(encoding="utf-8")
        self.assertEqual(contract.records(text), ["D01", "D02", "D03"])
        for code in contract.records(text):
            self.assertRegex(text, rf"<!-- \d{{4}}-\d\d-\d\d \d\d:\d\d:\d\d -->\n<!-- jumpyspec:entry decision\.{code} -->")
            self.assertIn(f"## Decision {code[1:]} - {INPUT['title']}\n", text)
            self.assertEqual(contract.record_field(text, code, "state"), "[active] - Active")
            self.assertEqual(contract.record_field(text, code, "decided_by"), INPUT["decided_by"])
            for part in ("context", "choice", "impact"):
                self.assertEqual(contract.record_section(text, code, part), INPUT[part])
        self.assertEqual(text.count("<!-- jumpyspec:section decision."), 9)

    def test_nested_root_localized_labels_gaps_crlf_and_no_final_newline(self):
        area = self.project / "_docs/Region"
        area.mkdir()
        (area.parent / "APP-DEMO").rename(area / "APP-DEMO")
        self.roots = ["--docs-root", str(area)]
        self.log = area / "APP-DEMO/APP-DEMO-001/03_decision.md"
        text = self.log.read_text(encoding="utf-8") + (
            "\n<!-- jumpyspec:entry decision.D03 -->\n## Beschluss 03\n### Notizen\n\nD30\n"
            "<!-- jumpyspec:entry decision.D01 -->\n## Beschluss 01\n"
            "~~~md\n<!-- jumpyspec:section decision.D90.impact -->\n~~~"
        )
        self.log.write_bytes(text.replace("\n", "\r\n").encode())
        self.append("D04")
        self.assertNotIn(b"\n", self.log.read_bytes().replace(b"\r\n", b""))
        self.assertEqual(contract.records(self.log.read_bytes().decode()), ["D03", "D01", "D04"])
        self.assertFalse((area.parent / "APP-DEMO").exists())

    def test_number_past_99_and_preserve_translated_labels(self):
        self.append("D01")
        text = self.log.read_text(encoding="utf-8")
        text = text.replace("D01", "D99").replace("Decision 01", "Decisione 99").replace("**State**", "**Stato**")
        self.log.write_text(text, encoding="utf-8")
        self.append("D100")
        self.assertIn("## Decision 100 - ", self.log.read_text(encoding="utf-8"))

    def test_three_missing_entry_markers_and_mixed_log(self):
        for code in ("D01", "D02", "D03"):
            self.append(code)
        text = self.log.read_text(encoding="utf-8")
        for code in ("D03", "D02", "D01"):
            text = text.replace(f"<!-- jumpyspec:entry decision.{code} -->\n", "")
            self.log.write_text(text, encoding="utf-8")
            self.reject()
        self.assertEqual(contract.records(text), [])
        self.assertEqual(text.count("<!-- jumpyspec:section decision."), 9)

    def test_ambiguous_numbers_or_unsafe_target_leave_project_untouched(self):
        base = self.log.read_text(encoding="utf-8")
        first = "\n<!-- jumpyspec:entry decision.D01 -->\n## Decision 01\n"
        for text in (
            base.replace("APP-DEMO-001", "APP-DEMO-002"),
            base.replace("file: 03_decision.md", "file: 01_analysis.md"),
            base.replace("document-schema:", "former-schema:"),
            base.replace("document/v1", "document/v2"),
            base + first * 2, base + first + first.replace("D01", "D001"),
            base + first.replace("D01", "D1"),
            base + first + "<!-- jumpyspec:field decision.D02.state -->\n",
            base + "```\nExample",
        ):
            with self.subTest(text=text):
                self.log.write_text(text, encoding="utf-8")
                self.reject()
        self.log.unlink()
        self.reject()

    def test_bad_payload_does_not_change_any_project_file(self):
        for body in (b"{", b"\xff", json.dumps({**INPUT, "code": "D02"}).encode()):
            self.payload.write_bytes(body)
            self.reject()

    def test_concurrent_writer_cannot_allocate_the_same_number(self):
        with self.log.open("r+b") as log:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(log.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(log, fcntl.LOCK_EX)
            self.cli("add_decision.py", "--input", str(self.payload), success=False)
        self.append("D01")


if __name__ == "__main__":
    unittest.main()
