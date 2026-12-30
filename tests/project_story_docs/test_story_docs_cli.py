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

    def test_command_help_and_missing_operation(self):
        for path, names in [((), ["scaffold", "decision", "overview"]), (("decision",), ["add"]),
                            (("overview",), ["add", "retire"])]:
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
