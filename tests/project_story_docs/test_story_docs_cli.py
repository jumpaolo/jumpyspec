"""Replay story workflows using only the files distributed in the skill catalog."""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).parents[2] / "skills"
sys.path.insert(0, str(SKILLS / "project-story-docs/scripts"))
from common.output import ReadStatus, render_read  # noqa: E402


STORY = "APP-DEMO-001"
LEGACY = {
    "scaffold": "scaffold_story_docs.py",
    "decision add": "add_decision.py",
    "overview add": "add_overview_entries.py",
    "overview retire": "retire_overview_entry.py",
}
DECISION = {"title": "Città", "decided_by": "PO", "context": "First\nSecond",
            "choice": "Keep **original** titles.", "impact": "L'elenco è invariato."}
ENTRIES = {"requirements": ["Città\nSecond line.", "Other"], "constraints": ["Offline"],
           "acceptance_criteria": ["Ignore case."]}


def snapshot(root):
    # Normalize only the two generated timestamp positions. Preserve all other bytes.
    return {path.relative_to(root): re.sub(rb"(?m)^(date: |<!-- )\d{4}-\d\d-\d\d \d\d:\d\d:\d\d",
                                           rb"\1TIME", path.read_bytes())
            for path in root.rglob("*") if path.is_file()}


class StoryDocsCliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        source = SKILLS / "project-story-docs"
        skill = self.root / "isolated skill"
        catalog = json.loads((SKILLS / "index.json").read_text(encoding="utf-8"))
        entry = next(s for s in catalog["skills"] if s["name"] == source.name)
        for name in entry["files"]:
            (skill / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, skill / name)
        self.scripts = skill / "scripts"

    def cli(self, script, *args, data=b"", status=0):
        proc = subprocess.run([sys.executable, "-B", "-S", self.scripts / script, *args],
                              cwd=self.root, input=data, capture_output=True, timeout=15)
        self.assertEqual(proc.returncode, status, (args, proc.stdout, proc.stderr))
        self.assertNotIn(b"Traceback", proc.stderr)
        return proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")

    def read(self, area, operation, *args, status=0):
        def files():
            return {p: (p.stat().st_mtime_ns, p.read_bytes())
                    for p in self.docs.rglob("*") if p.is_file()}

        before = files()
        out, err = self.cli("story_docs.py", *area.split(), operation, STORY, *args,
                            "--docs-root", self.docs, status=status)
        self.assertEqual(files(), before)
        if status:
            self.assertEqual(out, "")
            self.assertIn("error:", err)
            return err
        self.assertEqual(err, "")
        if "markdown" in args:
            return out
        result = json.loads(out)
        self.assertEqual(result["story"], STORY)
        self.assertEqual(result["source"], {"overview": "00_overview.md", "analysis pa": "01_analysis.md",
                                            "decision": "03_decision.md"}[area])
        return result["items"]

    def story(self):
        self.docs = self.root / "example area"
        self.cli("story_docs.py", "scaffold", STORY, "--docs-root", self.docs)
        return self.docs / "APP-DEMO" / STORY

    def test_overview_read_round_trip(self):
        folder = self.story()
        target = (STORY, "--docs-root", self.docs)
        self.cli("story_docs.py", "decision", "add", *target, "--input", "-", data=json.dumps(DECISION).encode())
        payload = {**ENTRIES, "requirements": ["First", "Second", "Città\nContinued."]}
        self.cli("story_docs.py", "overview", "add", *target, "--input", "-", data=json.dumps(payload).encode())
        self.cli("story_docs.py", "overview", "retire", *target, "--code", "R03", "--decision", "D01")
        path = folder / "00_overview.md"
        text = path.read_text(encoding="utf-8").replace("## Objective", "## Obiettivo\n\nSolo qui.")
        text = text.replace("- **R01**", "~~~\n- **R03** Example\n~~~\n- **R01**")
        path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
        item = {"code": "R03", "type": "requirements", "state": "retired",
                "text": "Città\n  Continued.", "decision": "D01"}
        self.assertEqual(self.read("overview", "get", "R03"), [item])
        self.assertEqual(self.read("overview", "list", "--state", "retired"), [item])
        active = self.read("overview", "list", "--type", "requirements", "--state", "active")
        self.assertEqual([x["code"] for x in active], ["R01", "R02"])
        self.assertEqual([x["code"] for x in self.read("overview", "list")], ["R01", "R02", "R03", "C01", "AC01"])
        self.assertEqual(self.read("overview", "get", "AC01")[0]["text"], "Ignore case.")
        self.assertEqual(self.read("overview", "list", "--type", "constraints", "--state", "retired"), [])
        md = self.read("overview", "get", "R03", "--format", "markdown")
        for value in (STORY, "00_overview.md", *item.values()):
            self.assertIn(value, md)
        self.assertNotIn("Second", md)
        section = self.read("overview", "get", "--section", "objective")[0]
        self.assertIn("Solo qui.", section["text"])
        self.assertNotIn("jumpyspec:", section["text"])
        self.assertNotIn("R01", section["text"])

    def test_overview_read_errors_and_empty_list(self):
        path = self.story() / "00_overview.md"
        self.assertEqual(self.read("overview", "list"), [])
        self.read("overview", "get", "R99", status=3)
        self.read("overview", "get", "PA01", status=2)
        self.read("overview", "get", "R01", "--section", "context", status=2)
        self.read("overview", "list", "--state", "unknown", status=2)
        text = path.read_text(encoding="utf-8")
        for replacement, status in [("## Requirements\n- **R01** One\n- **R01** Two", 4),
                                    ("## Requirements\n~~~", 1)]:
            path.write_text(text.replace("## Requirements", replacement), encoding="utf-8")
            self.read("overview", "get", "R01", status=status)
        path.write_text(text.replace("story.objective", "story.other"), encoding="utf-8")
        self.read("overview", "get", "--section", "objective", status=3)
        path.write_text(text.replace(STORY, "APP-DEMO-002"), encoding="utf-8")
        self.read("overview", "list", status=1)
        path.write_text("Legacy\n", encoding="utf-8")
        self.read("overview", "list", status=5)
        path.unlink()
        self.read("overview", "list", status=1)

    def test_open_points_keep_references_separate_from_citations(self):
        path = self.story() / "01_analysis.md"
        self.assertEqual(self.read("analysis pa", "list"), [])
        text = path.read_text(encoding="utf-8").replace("## Open questions", "## Domande")
        text += """
- **PA01** [open] - Consider D05 and F02T01.
- **PA03** [resolved] - (D05) Città
  Second line mentions D07.
~~~
- **PA03** [open] - Fenced example.
~~~
- **PA04** [resolved] - (F01T01) Done.
- **PA05** [resolved] - See (D05).
- Free note.
"""
        path.write_bytes(text.replace("\n", "\r\n").encode("utf-8-sig"))
        item = {"code": "PA03", "state": "resolved", "text": "Città\n  Second line mentions D07.",
                "reference": "D05"}
        self.assertEqual(self.read("analysis pa", "get", "PA03"), [item])
        md = self.read("analysis pa", "get", "PA03", "--format", "markdown")
        for value in (STORY, "01_analysis.md", *item.values()):
            self.assertIn(value, md)
        self.assertNotIn("PA04", md)
        self.assertEqual(self.read("analysis pa", "list", "--state", "open"),
                         [{"code": "PA01", "state": "open", "text": "Consider D05 and F02T01."}])
        resolved = self.read("analysis pa", "list", "--state", "resolved")
        self.assertEqual([x.get("reference") for x in resolved], ["D05", "F01T01", None])
        self.assertEqual(resolved[-1]["text"], "See (D05).")
        self.read("analysis pa", "get", "PA02", status=3)
        path.write_text(text.replace("PA05", "PA01"), encoding="utf-8")
        self.read("analysis pa", "list", status=4)
        for invalid in ("[resolved] - (F01T01 / D13 / D18)", "[open] - (D05)", "[unknown]"):
            path.write_text(text.replace("[resolved] - (D05)", invalid), encoding="utf-8")
            self.read("analysis pa", "get", "PA03", status=1)
            self.read("analysis pa", "list", status=1)

    def test_decision_fields_sections_and_history(self):
        path = self.story() / "03_decision.md"
        self.assertEqual(self.read("decision", "list"), [])
        payload = {**DECISION, "choice": "Keep it.\n~~~\n<!-- jumpyspec:entry decision.D05 -->\n## Example\n~~~"}
        for data in (payload, DECISION):
            self.cli("story_docs.py", "decision", "add", STORY, "--docs-root", self.docs, "--input", "-",
                     data=json.dumps(data).encode())
        text = path.read_text(encoding="utf-8").replace("D01", "D05").replace("D02", "D06")
        text = text.replace("## Decision 01", "## Scelta 05").replace("### Decision", "### Scelta")
        text = text.replace("[active] - Active", "[superseded] - Sostituita da D06", 1)
        path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
        status = {"code": "D05", "state": "superseded", "superseded_by": "D06"}
        summary = {**status, "heading": "Scelta 05 - Città"}
        self.assertEqual(self.read("decision", "list", "--state", "superseded"), [summary])
        self.assertEqual([i["code"] for i in self.read("decision", "list")], ["D05", "D06"])
        self.assertEqual(self.read("decision", "get", "D05", "--field", "state"), [status])
        self.assertEqual(self.read("decision", "get", "D05", "--field", "decided_by"), [{**status, "decided_by": "PO"}])
        self.assertEqual(self.read("decision", "get", "D05"),
                         [{**summary, **{k: v for k, v in payload.items() if k != "title"}}])
        for part in ("context", "choice", "impact"):
            self.assertEqual(self.read("decision", "get", "D05", "--section", part), [{**status, part: payload[part]}])
        md = self.read("decision", "get", "D05", "--section", "choice", "--format", "markdown")
        for value in (STORY, "03_decision.md", *status.values(), payload["choice"]):
            self.assertIn(value, md)
        for excluded in ("PO", payload["context"], payload["impact"], DECISION["choice"]):
            self.assertNotIn(excluded, md)
        self.read("decision", "get", "D99", status=3)
        self.read("decision", "get", "D05", "--field", "state", "--section", "choice", status=2)
        path.write_text(text.replace("D06", "D05"), encoding="utf-8")
        self.read("decision", "get", "D05", status=4)
        path.write_text(text.replace("D05.choice", "D05.other"), encoding="utf-8")
        self.read("decision", "get", "D05", "--section", "choice", status=3)
        self.read("decision", "get", "D05", status=1)
        path.write_text(text.replace("Sostituita da D06", "Unknown"), encoding="utf-8")
        self.read("decision", "list", status=1)

    def test_command_help_and_missing_operation(self):
        for path, names in [((), ["scaffold", "decision", "overview", "analysis"]),
                            (("analysis",), ["pa"]), (("analysis", "pa"), ["get", "list"]),
                            (("decision",), ["add", "get", "list"]),
                            (("overview",), ["add", "retire", "get", "list"])]:
            with self.subTest(path=path):
                out, _ = self.cli("story_docs.py", *path, "--help")
                for name in names:
                    self.assertIn(name, out)
                self.cli("story_docs.py", *path, status=2)
        for operation in LEGACY:
            out, _ = self.cli("story_docs.py", *operation.split(), "--help")
            self.assertIn("--project-root", out)
            self.assertIn("--docs-root", out)

    def workflow(self, name, *, legacy=False, stdin=False):
        docs = self.root / name / "_docs" / "sample area"
        story = docs / "APP-DEMO" / STORY
        results = []

        def invoke(operation, *args, payload=None, status=0):
            before = snapshot(docs)
            data = b""
            if payload is not None:
                raw = json.dumps(payload, ensure_ascii=False).encode("utf-8-sig")
                if stdin:
                    data = raw if legacy else raw.removeprefix(b"\xef\xbb\xbf")
                    args = (*args, "--input", "-")
                else:
                    path = self.root / "example input.json"
                    path.write_bytes(raw)
                    args = (*args, "--input", path)
            command = [LEGACY[operation]] if legacy else ["story_docs.py", *operation.split()]
            out, err = self.cli(*command, *args, "--docs-root", docs, data=data, status=status)
            after = snapshot(docs)
            if status:
                self.assertEqual(before, after)
                self.assertIn("error:", err)
            results.append((out.replace(str(docs), "DOCS"), err, after))
            return out

        invoke("scaffold", "--next", "--project-code", "APP-DEMO", "--language", "it",
               "--title", "Catalogue", "--with-design")
        self.assertEqual(len(snapshot(docs)), 6)
        self.assertIn("skip ", invoke("scaffold", STORY))
        self.assertIn("Added D01", invoke("decision add", STORY, payload=DECISION))
        log = story / "03_decision.md"
        self.assertEqual(log.read_bytes().count(b"jumpyspec:entry decision."), 1)
        self.assertIn(DECISION["impact"].encode(), log.read_bytes())
        self.assertIn("R01, R02, C01, AC01", invoke("overview add", STORY, payload=ENTRIES))
        args = (STORY, "--code", "R02", "--decision", "D01")
        self.assertIn("Retired R02", invoke("overview retire", *args))
        self.assertIn("Already retired", invoke("overview retire", *args))
        self.assertIn("R03", invoke("overview add", STORY, payload={"requirements": ["Next"]}))
        self.assertIn(b"- **R02** [retired] - (D01) Other\n- **R03** Next",
                      (story / "00_overview.md").read_bytes())
        invoke("scaffold", "invalid", status=1)
        invoke("decision add", STORY, payload={**DECISION, "code": "D02"}, status=1)
        invoke("overview add", STORY, payload={"requirements": ["ok"], "constraints": []}, status=1)
        invoke("overview retire", STORY, "--code", "R01", "--decision", "D99", status=1)
        return results

    def test_commands_match_previous_entry_points(self):
        baseline = self.workflow("old commands", legacy=True)
        self.assertEqual(self.workflow("new commands"), baseline)
        self.assertEqual(self.workflow("stdin commands", stdin=True), baseline)
        self.assertEqual(self.workflow("compatibility stdin", legacy=True, stdin=True), baseline)

    def test_new_entry_point_respects_locks_and_replays_documented_stdin(self):
        project = self.root / "example project"
        target = (STORY, "--project-root", project)
        self.cli("story_docs.py", "scaffold", *target)
        story = project / "_docs" / "APP-DEMO" / STORY
        guide = (self.scripts.parent / "SKILL.md").read_text(encoding="utf-8")
        raw = guide.split("--input - <<'JSON'\n", 1)[1].split("\nJSON\n", 1)[0].encode("utf-8")
        add = ("story_docs.py", "overview", "add", *target, "--input", "-")
        self.assertIn("Added R01, AC01", self.cli(*add, data=raw)[0])
        lock = story / ".00_overview.md.lock"
        lock.write_bytes(b"other writer")
        before = snapshot(project)
        self.cli(*add, data=raw, status=1)
        self.cli("story_docs.py", "overview", "retire", *target, "--code", "R01", status=1)
        self.assertEqual(before, snapshot(project))
        lock.unlink()
        before = snapshot(project)
        with (story / "03_decision.md").open("r+b") as log:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(log.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(log, fcntl.LOCK_EX)
            self.cli("story_docs.py", "decision", "add", *target, "--input", "-",
                     data=json.dumps(DECISION).encode("utf-8"), status=1)
        self.assertEqual(before, snapshot(project))

    def test_bad_json_is_rejected_identically_before_writing(self):
        project = self.root / "example project"
        target = (STORY, "--project-root", project)
        self.cli("story_docs.py", "scaffold", *target)
        path = self.root / "bad.json"
        before = snapshot(project)
        for area in ("decision", "overview"):
            for raw in (b"", b"\xff", b"{", b"[]", b'{"a":1,"a":2}', b'{"state":"active"}'):
                with self.subTest(area=area, raw=raw):
                    args = ("story_docs.py", area, "add", *target, "--input")
                    path.write_bytes(raw)
                    normal = self.cli(*args, path, status=1)
                    piped = self.cli(*args, "-", data=raw, status=1)
                    self.assertEqual(normal, piped)
                    self.assertEqual(piped[0], "")
                    self.assertIn("error:", piped[1])
                    self.assertEqual(snapshot(project), before)


class ReadOutputTest(unittest.TestCase):
    def test_selected_fields_and_empty_results(self):
        fields = [{"code": "D02", "choice": "Città\n**Test**"}]
        for items in (fields, []):
            payload = render_read(STORY, "03_decision.md", items, output_format="json")
            self.assertEqual(json.loads(payload), {"story": STORY, "source": "03_decision.md", "items": items})
            md = render_read(STORY, "03_decision.md", items, output_format="markdown")
            for text in (STORY, "03_decision.md", *(fields[0].values() if items else ["No matching entries."])):
                self.assertIn(text, md)
        with self.assertRaises(ValueError):
            render_read(STORY, "03_decision.md", fields, output_format="invalid")
        self.assertEqual((ReadStatus.NOT_FOUND, ReadStatus.AMBIGUOUS, ReadStatus.UNMANAGED), (3, 4, 5))
