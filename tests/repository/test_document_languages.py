"""Artifact language and standalone execution, using only the runtime standard library."""
from __future__ import annotations

from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).parents[2]


class DocumentLanguageTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / "customer project with spaces"
        self.project.mkdir()
        self.docs = self.project / "_docs/APP-DEMO"
        self.installed = self.root / "installed plugin with spaces"
        shutil.copytree(ROOT / "skills", self.installed,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        self.cwd = self.root / "unrelated working directory"
        self.cwd.mkdir()

    def run_cli(self, skill: str, script: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", "-S", str(self.installed / skill / "scripts" / script), *args],
            cwd=self.cwd, check=False, capture_output=True, text=True,
        )

    def story(self, language: str, number: int = 1) -> subprocess.CompletedProcess[str]:
        return self.run_cli("project-story-docs", "scaffold_story_docs.py", f"APP-DEMO-{number:03d}",
                            "--project-root", str(self.project), "--language", language, "--with-design")

    def scaffold(self, kind: str, *args: str) -> subprocess.CompletedProcess[str]:
        scripts = {"issues": ("project-issue-tracker", "scaffold_issues.py"),
                   "debt": ("project-tech-debt", "scaffold_tech_debt.py"),
                   "planning": ("project-story-planning", "update_planning.py")}
        skill, script = scripts[kind]
        return self.run_cli(skill, script, "APP-DEMO", "--project-root", str(self.project), *args)

    def snapshot(self) -> dict[str, tuple[bytes, int]]:
        return {str(p.relative_to(self.project)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.project.rglob("*") if p.is_file()}

    def assert_success(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_new_projects_default_to_english_and_codes_must_be_iso_639_1(self) -> None:
        self.docs.mkdir(parents=True)
        self.assert_success(self.run_cli("project-story-docs", "scaffold_story_docs.py", "APP-DEMO-001",
                                         "--project-root", str(self.project)))
        self.assertIn("\nlanguage: en\n", (self.docs / "APP-DEMO-001/00_overview.md").read_text(encoding="utf-8"))
        before = self.snapshot()
        for value in ("IT", "ita", "it-IT", "italiano"):
            with self.subTest(value=value):
                result = self.scaffold("issues", "--language", value)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ISO 639-1", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_english_flow_infers_language_and_keeps_user_text_and_evidence(self) -> None:
        self.assert_success(self.story("en"))
        overview = self.docs / "APP-DEMO-001/00_overview.md"
        self.assertIn("## Objective", overview.read_text(encoding="utf-8"))
        self.assertIn("## Implementation flow", (overview.parent / "04_design.md").read_text(encoding="utf-8"))
        title = "Literal {title}: Da fare — synthetic example"
        self.assert_success(self.scaffold("issues", "--add", "--title", title, "--area", "API | UI",
                                          "--severity", "low"))
        detail = self.docs / "_issues/ISS-0001.md"
        content = detail.read_text(encoding="utf-8").replace("- Defect confirmation: to verify.",
                                            "- Defect confirmation: confirmed in case A.\n- Proof: expected=2, actual=1.")
        detail.write_text(content, encoding="utf-8")
        self.assertIn(title, content)
        self.assertIn("**Severity**: [low] - Low", content)
        result = self.run_cli("project-issue-tracker", "update_issue_status.py", str(detail),
                              "--work-state", "started", "--context", "Correction started; Da fare {literal} remains user text.")
        self.assert_success(result)
        changed = detail.read_text(encoding="utf-8")
        self.assertIn("**State**: `[~]` In progress", changed)
        self.assertIn("- Proof: expected=2, actual=1.", changed)
        self.assertIn("Da fare {literal}", changed)
        register = (detail.parent / "00_issues.md").read_text(encoding="utf-8")
        self.assertIn("| `[~]` | [ISS-0001]", register)
        self.assertIn("API \\| UI", register)
        self.assert_success(self.scaffold("debt", "--add", "--evergreen", "--area", "src/example.py",
                                          "--description", title, "--severity", "high"))
        debt = (self.docs / "_tech_debt/TD-0001.md").read_text(encoding="utf-8")
        self.assertIn("**Status**: [e] Evergreen", debt)
        self.assertIn("**Severity**: [high] - High", debt)
        self.assertIn(title, debt)
        self.assert_success(self.scaffold("planning"))
        planning = (self.docs / "planning.md").read_text(encoding="utf-8")
        self.assertIn("## Status convention", planning)
        self.assertIn("| APP-DEMO-001 | Describe the expected outcome.", planning)
        self.assertFalse((self.cwd / "_docs").exists())
        self.assertFalse((self.installed / "_docs").exists())

    def test_italian_text_uses_the_english_templates_and_is_inherited(self) -> None:
        self.assert_success(self.story("it"))
        self.assert_success(self.scaffold("issues", "--add", "--title", "Caso sintetico", "--area", "API"))
        self.assert_success(self.scaffold("debt", "--add", "--area", "API", "--description", "Debito sintetico"))
        self.assert_success(self.scaffold("planning"))
        # The template is English; the header records that the text is written in Italian.
        for path in (self.docs / "APP-DEMO-001/00_overview.md", self.docs / "_issues/ISS-0001.md",
                     self.docs / "_tech_debt/TD-0001.md", self.docs / "planning.md"):
            with self.subTest(document=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("\nlanguage: it\n", text)
        self.assertIn("**State**: `[ ]` To do", (self.docs / "_issues/ISS-0001.md").read_text(encoding="utf-8"))
        self.assertIn("**Severity**: [medium] - Medium", (self.docs / "_tech_debt/TD-0001.md").read_text(encoding="utf-8"))
        before = self.snapshot()
        self.assert_success(self.scaffold("issues"))
        self.assert_success(self.scaffold("debt"))
        self.assert_success(self.scaffold("planning", "--check"))
        self.assertEqual(self.snapshot(), before)

    def test_explicit_language_is_scoped_to_new_files_without_rewriting_existing_work(self) -> None:
        self.assert_success(self.story("it"))
        self.assert_success(self.scaffold("issues"))
        original = (self.docs / "APP-DEMO-001/00_overview.md").read_bytes()
        registry = self.docs / "_issues/00_issues.md"
        original_registry = registry.read_bytes()
        self.assert_success(self.story("de", 2))
        self.assertIn("\nlanguage: de\n", (self.docs / "APP-DEMO-002/00_overview.md").read_text(encoding="utf-8"))
        self.assert_success(self.scaffold("issues", "--language", "en", "--add", "--title", "Scoped example", "--area", "API"))
        detail = self.docs / "_issues/ISS-0001.md"
        self.assertIn("\nlanguage: en\n", detail.read_text(encoding="utf-8"))
        self.assert_success(self.run_cli("project-issue-tracker", "update_issue_status.py", str(detail),
                                        "--work-state", "started", "--context", "Correction started in the scoped English issue."))
        self.assertIn("**State**: `[~]` In progress", detail.read_text(encoding="utf-8"))
        self.assertEqual((self.docs / "APP-DEMO-001/00_overview.md").read_bytes(), original)
        self.assertIn("\nlanguage: it\n", registry.read_text(encoding="utf-8"), "the register keeps its language")
        self.assertTrue(registry.read_bytes().startswith(original_registry.split(b"<!-- jumpyspec:table")[0]))

    def test_different_languages_in_a_project_are_not_an_error(self) -> None:
        self.assert_success(self.story("en"))
        self.assert_success(self.story("it", 2))
        self.assert_success(self.scaffold("debt"))
        self.assert_success(self.scaffold("planning"))

    def test_language_metadata_is_read_from_crlf_without_rewriting_the_source(self) -> None:
        self.docs.mkdir(parents=True)
        planning = self.docs / "planning.md"
        planning.write_bytes(b"<!--\r\nfile: planning.md\r\nlanguage: it\r\n-->\r\n# Planning\r\n")
        before = (planning.read_bytes(), planning.stat().st_mtime_ns)
        self.assert_success(self.scaffold("debt", "--add", "--area", "API", "--description", "Caso sintetico"))
        self.assertIn("\nlanguage: it\n", (self.docs / "_tech_debt/TD-0001.md").read_text(encoding="utf-8"))
        self.assertEqual((planning.read_bytes(), planning.stat().st_mtime_ns), before)

    def test_english_historical_confirmed_issue_is_converted_only_with_context(self) -> None:
        issues = self.docs / "_issues"
        issues.mkdir(parents=True)
        v1 = "<!--\nlanguage: en\ndocument-schema: jumpyspec.document/v1\n-->\n"
        detail_text = ("{v1}# {code}\n\n<!-- jumpyspec:field issue.state -->\n- **State**: `[~]` Confirmed\n\n"
                       "<!-- jumpyspec:section issue.triage -->\n## Triage\n\n- {note}\n")
        detail = issues / "ISS-0001.md"
        detail.write_text(detail_text.format(v1=v1, code="ISS-0001", note="Proof: expected=2, actual=1."), encoding="utf-8")
        other = issues / "ISS-0002.md"
        other.write_text(detail_text.format(v1=v1, code="ISS-0002", note="Work progress unknown."), encoding="utf-8")
        register = issues / "00_issues.md"
        legend = (v1 + "# Issues\n\n<!-- jumpyspec:section issue.states -->\n### States\n\n"
                  "| Marker | State | Meaning |\n| --- | --- | --- |\n| `[~]` | Confirmed | Reproduced, awaiting correction. |\n\n")
        row = "| `[~]` | [ISS-0002](ISS-0002.md) | Other | API | Medium | Example | - | Confirmed |\n"
        register.write_text(legend + "<!-- jumpyspec:table issue.register state,id,title,area,severity,origin,links,outcome -->\n"
                            "| State | ID | Title | Area | Severity | Origin | Stories / tasks / TD | Outcome |\n"
                            "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
                            "| `[~]` | [ISS-0001](ISS-0001.md) | Selected | API | Medium | Example | - | Confirmed |\n" + row, encoding="utf-8")
        before = self.snapshot()
        result = self.run_cli("project-issue-tracker", "update_issue_status.py", str(detail), "--work-state", "unknown")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Uncertain", result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assert_success(self.run_cli("project-issue-tracker", "update_issue_status.py", str(detail),
                                        "--work-state", "not-started", "--context", "Confirmed and assigned; no correction has started."))
        self.assertIn("**State**: `[ ]` To do", detail.read_text(encoding="utf-8"))
        self.assertNotIn("historical state", detail.read_text(encoding="utf-8"), "the label is not read")
        self.assertIn("- Proof: expected=2, actual=1.", detail.read_text(encoding="utf-8"))
        self.assertIn("| `[ ]` | [ISS-0001]", register.read_text(encoding="utf-8"))
        self.assertTrue(register.read_text(encoding="utf-8").startswith(legend))
        self.assertIn(row, register.read_text(encoding="utf-8"))
        self.assertIn("- ISS-0001\n", register.read_text(encoding="utf-8"))
        self.assertNotIn("- ISS-0002\n", register.read_text(encoding="utf-8"))
        self.assertEqual((other.read_bytes(), other.stat().st_mtime_ns), before[str(other.relative_to(self.project))])

    def test_english_execution_plan_and_typed_dependency_cycles(self) -> None:
        self.assert_success(self.story("en"))
        self.assert_success(self.story("en", 2))
        self.assert_success(self.scaffold("planning"))
        proposal = self.root / "proposal.json"
        entries = [{"story": "APP-DEMO-001", "next_delivery": "delivery(APP-DEMO-001.F01T01)", "conditions": "coordinates(APP-DEMO-002)"},
                   {"story": "APP-DEMO-002", "next_delivery": "delivery(APP-DEMO-002.F01T01)", "conditions": "requires(APP-DEMO-001.F01T01)"}]
        proposal.write_text(json.dumps(entries), encoding="utf-8")
        result = self.run_cli("project-story-planning", "manage_execution_plan.py", "APP-DEMO",
                              "--project-root", str(self.project), "--mode", "create", "--proposal", str(proposal), "--updated-by", "Codex")
        self.assert_success(result)
        self.assertIn("unmet prerequisite", result.stderr)
        plan = self.docs / "execution_plan.md"
        self.assertIn("| Priority | Story | Status |", plan.read_text(encoding="utf-8"))
        before = self.snapshot()
        entries[0]["conditions"] = "requires(APP-DEMO-002.F01T01)"
        proposal.write_text(json.dumps(entries), encoding="utf-8")
        result = self.run_cli("project-story-planning", "manage_execution_plan.py", "APP-DEMO",
                              "--project-root", str(self.project), "--proposal", str(proposal), "--updated-by", "Codex")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Cycle", result.stderr)
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
