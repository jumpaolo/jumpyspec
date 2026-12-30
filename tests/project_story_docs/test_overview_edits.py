"""Incremental overview edits from a standalone copy with no site packages."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).parents[2] / "skills/project-story-docs/scripts"
sys.path.insert(0, str(SCRIPTS))

import document_contract as contract  # noqa: E402
import overview  # noqa: E402


class OverviewEditTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "example project"
        self.scripts = self.root / "isolated skill" / "scripts"
        shutil.copytree(SCRIPTS.parent, self.scripts.parent, ignore=shutil.ignore_patterns("__pycache__"))
        self.payload = self.root / "input file.json"
        self.roots = ["--project-root", self.project]
        self.path = self.project / "_docs/APP-DEMO/APP-DEMO-001/00_overview.md"
        self.cli("scaffold_story_docs.py", "--language", "it")

    def snapshot(self):
        return {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.project.rglob("*") if p.is_file()}

    def cli(self, name, *args, success=True):
        before = self.snapshot()
        result = subprocess.run(
            [sys.executable, "-B", "-S", self.scripts / name, "APP-DEMO-001", *self.roots, *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        if not success:
            self.assertIn("error:", result.stderr)
            self.assertEqual(before, self.snapshot())
        return result.stdout

    def add(self, data, success=True):
        self.payload.write_bytes(data if isinstance(data, bytes) else json.dumps(
            data, ensure_ascii=False).encode("utf-8-sig"))
        return self.cli("add_overview_entries.py", "--input", self.payload, success=success)

    def retire(self, code, *args, success=True):
        return self.cli("retire_overview_entry.py", "--code", code, *args, success=success)

    def decision(self):
        self.payload.write_text(json.dumps(dict(title="Change", decided_by="PO", context="Old",
                                                choice="Remove", impact="New")), encoding="utf-8")
        self.cli("add_decision.py", "--input", self.payload)

    def test_retire_preserves_every_other_byte_and_reserves_all_three_series(self):
        data = {category: ["One", "Two", "Città\nContinua."] for category in overview.SECTIONS}
        self.add(data)
        self.decision()
        original = self.path.read_bytes().replace(b"\n", b"\r\n")
        self.path.write_bytes(original)
        expected = original
        before = self.snapshot()
        for series in ("R", "C", "AC"):
            code = series + "03"
            args = ("--decision", "D01") if series != "C" else ()
            self.retire(code, *args)
            old = f"**{code}** ".encode()
            expected = expected.replace(old, old + b"[retired] - " + (b"(D01) " if args else b""))
            self.assertEqual(self.path.read_bytes(), expected)
            retired = self.snapshot()
            self.assertIn("Already retired", self.retire(code, *args))
            self.assertEqual(self.snapshot(), retired)
        self.assertIn("R04, C04, AC04", self.add({category: ["Next"] for category in data}))
        text = self.path.read_text(encoding="utf-8")
        for key in overview.SECTIONS.values():
            series = overview.prefix(key)
            self.assertEqual(contract.active_entries(text, key), [series + suffix for suffix in ("01", "02", "04")])
        after = self.snapshot()
        self.assertEqual([p for p in before if before[p] != after[p]], [self.path])

    def test_mixed_manual_entries_and_no_active_entries(self):
        original = self.path.read_text(encoding="utf-8").replace("- To be defined", (
            "- **R01** [retired]\n- **R02** [retired] Legacy\n- **R03** Show [retired]\n"
            "```\n- **R04** example\n```"), 1)
        self.path.write_bytes(original.encode())
        before = self.snapshot()
        for code in ("R01", "R02"):
            self.retire(code)
        self.assertEqual(before, self.snapshot())
        self.retire("R04", success=False)
        self.retire("R03")
        text = self.path.read_text(encoding="utf-8")
        self.assertEqual(text, original.replace("**R03** Show", "**R03** [retired] - Show"))
        self.assertEqual(contract.active_entries(text, "story.requirements"), [])
        self.assertEqual(contract.overview_entries(text, "story.requirements")[-1].text, "Show [retired]")
        self.assertIn("Added R04", self.add({"requirements": ["Next"]}))

    def test_empty_section_directly_before_another_marker(self):
        source = self.path.read_text(encoding="utf-8").replace("## Requirements\n\n- To be defined\n\n",
                                                             "## Requirements\n")
        self.path.write_bytes(source.encode())
        self.add({"requirements": ["Test"], "constraints": ["Offline"]})
        text = self.path.read_text(encoding="utf-8")
        self.assertEqual(contract.entry(text, "story.requirements", "R01"), "Test")
        self.assertEqual(contract.entry(text, "story.constraints", "C01"), "Offline")

    def test_unresolved_or_conflicting_decision_and_ambiguous_code(self):
        self.add({"requirements": ["One", "Two"]})
        for code in ("R1", "C01", "AC01", "PA01", "R03"):
            self.retire(code, success=False)
        self.retire("R01", "--decision", "D01", success=False)
        self.decision()
        self.decision()
        self.retire("R01", "--decision", "D01")
        self.retire("R01", "--decision", "D02", success=False)
        log = self.path.with_name("03_decision.md")
        base = log.read_bytes()
        for bad in (base.replace(b"D02", b"D01"), base.replace(b"APP-DEMO-001", b"APP-DEMO-002"),
                    base.replace(b"document-schema:", b"legacy:")):
            log.write_bytes(bad)
            self.retire("R02", "--decision", "D01", success=False)
        self.path.write_bytes(self.path.read_bytes().replace(b"R02", b"R01"))
        self.retire("R01", success=False)

    def test_selective_placeholder_and_incremental_additions(self):
        original = self.path.read_bytes()
        self.assertIn("R01, R02", self.add({"requirements": ["Città", "Second\nline"]}))
        self.assertEqual(self.path.read_bytes(), original.replace(
            b"- To be defined", "- **R01** Città\n- **R02** Second\n  line".encode(), 1))
        self.assertIn("C01, R03, AC01", self.add({
            "constraints": ["Offline"], "requirements": ["Third"], "acceptance_criteria": ["Done"]}))
        text = self.path.read_text(encoding="utf-8")
        self.assertNotIn("- To be defined", text)
        self.assertEqual(contract.entries(text, "story.requirements"), ["R01", "R02", "R03"])
        self.assertEqual(contract.entry(text, "story.constraints", "C01"), "Offline")
        self.assertEqual(contract.entry(text, "story.acceptance", "AC01"), "Done")

    def test_area_crlf_gaps_notes_examples_and_unmarked_sections(self):
        area = self.project / "_docs/area"
        area.mkdir()
        (area.parent / "APP-DEMO").rename(area / "APP-DEMO")
        self.roots = ["--docs-root", area]
        self.path = area / "APP-DEMO/APP-DEMO-001/00_overview.md"
        original = self.path.read_text(encoding="utf-8").replace("## Requirements", "## Requisiti")
        original = original.replace("- To be defined", (
            "- **R99** [retired]\n- **R03** Test\n  details\n\n- Note\n"
            "~~~md\n- **R200** Ignore\n<!-- jumpyspec:section story.constraints -->\n~~~\n\n"
            "## Free text\n\nKeep me."), 1)
        original = original.replace("- To be defined", "- To be defined\n- Notes", 1)
        original = original.rstrip().replace("\n", "\r\n")
        self.path.write_bytes(original.encode())
        self.assertIn("R100, C01, AC01", self.add({
            "requirements": ["Next"], "constraints": ["Limit"], "acceptance_criteria": ["A\nB"]}))
        expected = original.replace("~~~\r\n\r\n##", "~~~\r\n- **R100** Next\r\n\r\n##")
        expected = expected.replace("- Notes", "- Notes\r\n- **C01** Limit")
        expected = expected.removesuffix("- To be defined") + "- **AC01** A\r\n  B"
        self.assertEqual(self.path.read_bytes(), expected.encode())

    def test_invalid_input_never_writes(self):
        for data in (b"{", b"\xff", b'{"requirements":["ok"],"requirements":["x"]}',
                     None, [], {}, {"code": "R03"}, {"constraints": "text"}, {"requirements": []},
                     {"requirements": ["ok"], "constraints": [None]}, {"requirements": [{"text": "x"}]}):
            with self.subTest(data=data):
                self.add(data, success=False)
        for value in (" ", "[retired]", "[retired] - old", "- **R99** x", "**AC01** x",
                      "a\n\nb", "a\n<!-- jumpyspec:section story.acceptance -->", "a\n~~~"):
            with self.subTest(value=value):
                self.add({"requirements": [value]}, success=False)

    def test_unmanaged_wrong_target_or_ambiguous_second_section_aborts_all(self):
        original = self.path.read_text(encoding="utf-8")
        for text in (original.replace("document-schema:", "old-schema:"), original.replace("/v1", "/v2"),
                     original.replace("00_overview.md", "other.md"), original.replace("APP-DEMO-001", "OTHER-002"),
                     original.replace("story.constraints", "unknown"), original + "\n```\n",
                     original + "\n<!-- jumpyspec:section story.constraints -->\n## More\n",
                     *(original.replace("## Constraints", "## Constraints\n" + block) for block in (
                         "- **C03** Item\n- **C03** [retired]", "- **C03** Item\n- **C003** Item",
                         "- **C2** Text", "- **C01 Old"))):
            with self.subTest(text=text):
                self.path.write_bytes(text.encode())
                self.add({"requirements": ["ok"], "constraints": ["check"]}, success=False)

    def test_competing_edits_and_failed_replace(self):
        lock = self.path.with_name(".00_overview.md.lock")
        lock.write_bytes(b"other writer")
        self.add({"requirements": ["Test"]}, success=False)
        lock.unlink()
        original = self.path.read_bytes()

        def external_edit(text):
            self.path.write_bytes(original.replace(b"Context", b"CONTEXT"))
            return text + "\n", "message"

        with self.assertRaisesRegex(ValueError, "changed"):
            overview.update(self.path, "APP-DEMO-001", external_edit)
        self.assertEqual(self.path.read_bytes(), original.replace(b"Context", b"CONTEXT"))
        self.assertFalse(lock.exists())
        before = self.snapshot()
        with patch.object(Path, "replace", side_effect=OSError("test")), self.assertRaises(OSError):
            overview.update(self.path, "APP-DEMO-001", lambda text: (text + "\n", "message"))
        self.assertEqual(before, self.snapshot())
