"""Observable document compatibility with semantic IDs independent of display labels."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[2]


def strip_schema(text):
    """A document as written before the v1 contract: no schema declaration and no markers."""
    text = re.sub(r"(?m)^document-schema:.*\n", "", text)
    return re.sub(r"(?m)^<!-- jumpyspec:(?:section|field|table|entry) .*? -->\n", "", text)


class DocumentContractTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.installed = self.root / "isolated plugin with spaces"
        shutil.copytree(ROOT / "skills", self.installed,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        self.project = self.root / "customer project"
        self.project.mkdir()
        self.docs = self.project / "_docs/APP-DEMO"

    def run_cli(self, skill, script, *args):
        return subprocess.run([sys.executable, "-B", "-S", str(self.installed / skill / "scripts" / script), *map(str, args)],
                              cwd=self.root, capture_output=True, text=True)

    def success(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)

    def story(self, language="en", number=1):
        self.success(self.run_cli("project-story-docs", "scaffold_story_docs.py", f"APP-DEMO-{number:03}",
                                  "--project-root", self.project, "--language", language))

    def scaffold(self, kind, *args):
        skill, script = {"issues": ("project-issue-tracker", "scaffold_issues.py"),
                         "debt": ("project-tech-debt", "scaffold_tech_debt.py"),
                         "planning": ("project-story-planning", "update_planning.py")}[kind]
        return self.run_cli(skill, script, "APP-DEMO", "--project-root", self.project, *args)

    def issue(self, title="Synthetic issue", *args):
        self.success(self.scaffold("issues", "--add", "--title", title, "--area", "API", *args))

    def update(self, detail, state="started"):
        return self.run_cli("project-issue-tracker", "update_issue_status.py", detail,
                            "--work-state", state, "--context", "Synthetic correction evidence: expected=2, actual=1.")

    def snapshot(self):
        return {str(p.relative_to(self.project)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.project.rglob("*") if p.is_file()}

    def test_canonical_contract_and_all_standalone_copies_are_in_sync(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/sync_document_contract.py"), "--check"], capture_output=True, text=True)
        self.success(result)

    def test_multiple_phases_have_distinct_ids_and_keep_targeted_task_updates(self):
        self.story()
        tasklist = self.docs / "APP-DEMO-001/02_tasklist.md"
        content = tasklist.read_text(encoding="utf-8")
        phase = content[content.index("<!-- jumpyspec:section story.phase.F01 -->"):]
        phase_two = phase.replace("story.phase.F01", "story.phase.F02").replace("story.tasks.F01", "story.tasks.F02")
        phase_two = phase_two.replace("Phase 01 (F01)", "Phase 02 (F02)").replace("F01T01", "F02T01")
        tasklist.write_text(content + "\n" + phase_two, encoding="utf-8")
        self.success(self.run_cli("project-story-delivery", "update_tasklist_status.py", tasklist, "F02T01", "--status", "in_progress"))
        self.assertIn("| [ ] | F01T01 |", tasklist.read_text(encoding="utf-8"))
        self.assertIn("| [~] | F02T01 |", tasklist.read_text(encoding="utf-8"))
        self.success(self.scaffold("planning"))
        self.assertIn("| [~] | APP-DEMO-001 |", (self.docs / "planning.md").read_text(encoding="utf-8"))

    def test_objective_uses_id_with_arbitrary_label_and_ignores_code_examples(self):
        self.story()
        overview = self.docs / "APP-DEMO-001/00_overview.md"
        original = overview.read_text(encoding="utf-8").replace("## Objective", "## Customer-defined outcome")
        original = original.replace("Describe the expected outcome.", "Keep {user text} unchanged.")
        original = original.replace("## Customer-defined outcome\n\n", "## Customer-defined outcome\n\n```markdown\n## Objective\nWrong embedded example.\n```\n\n")
        sample = "```markdown\n<!-- jumpyspec:section story.objective -->\n## Objective\nWrong example.\n```\n\n"
        overview.write_text(original.replace("# APP-DEMO-001", sample + "# APP-DEMO-001", 1), encoding="utf-8")
        before = (overview.read_bytes(), overview.stat().st_mtime_ns)
        self.success(self.scaffold("planning"))
        self.assertIn("| APP-DEMO-001 | Keep {user text} unchanged. |", (self.docs / "planning.md").read_text(encoding="utf-8"))
        self.assertEqual((overview.read_bytes(), overview.stat().st_mtime_ns), before)

    def test_issue_state_table_and_triage_labels_can_change_without_losing_evidence(self):
        self.story()
        self.issue()
        detail = self.docs / "_issues/ISS-0001.md"
        detail.write_text(detail.read_text(encoding="utf-8").replace("**State**", "**Customer status**")
                          .replace("## Triage", "## Customer assessment")
                          .replace("- Defect confirmation: to verify.", "- Defect confirmation: reproduced.\n- Proof: expected=2, actual=1."), encoding="utf-8")
        register = detail.parent / "00_issues.md"
        headers = "| State | ID | Title | Area | Severity | Origin | Stories / tasks / TD | Outcome |"
        custom = "| A | B | C | D | E | F | G | H |"
        register.write_text(register.read_text(encoding="utf-8").replace(headers, custom), encoding="utf-8")
        self.success(self.update(detail))
        self.assertIn("**Customer status**: `[~]` In progress", detail.read_text(encoding="utf-8"))
        self.assertIn("## Customer assessment", detail.read_text(encoding="utf-8"))
        self.assertNotIn("## Triage", detail.read_text(encoding="utf-8"))
        self.assertIn("- Proof: expected=2, actual=1.", detail.read_text(encoding="utf-8"))
        self.assertIn("| `[~]` | [ISS-0001]", register.read_text(encoding="utf-8"))
        # A renamed corrective-work annotation is still recognized by its ID.
        detail.write_text(detail.read_text(encoding="utf-8").replace("- Correction work:", "- Custom progress:"), encoding="utf-8")
        self.success(self.update(detail, "not-started"))
        self.assertIn("Custom progress previous (historical):", detail.read_text(encoding="utf-8"))
        self.assertIn("- Proof: expected=2, actual=1.", detail.read_text(encoding="utf-8"))
        self.issue("Another issue")
        self.assertIn(custom, register.read_text(encoding="utf-8"))
        self.assertIn("ISS-0002", register.read_text(encoding="utf-8"))

    def test_debt_register_and_legend_use_ids_instead_of_labels(self):
        self.story()
        self.success(self.scaffold("debt"))
        register = self.docs / "_tech_debt/00_tech_debt.md"
        original = register.read_text(encoding="utf-8").replace("## Status convention", "## Customer lifecycle")
        original = original.replace("| Status | ID | Area | Short description | Severity | Linked story | Detail |",
                                    "| A | B | C | D | E | F | G |")
        # Exercise missing-legend-entry insertion without relabeling the heading.
        original = re.sub(r"(?m)^- \[e\].*\n", "", original)
        register.write_text(original, encoding="utf-8")
        self.success(self.scaffold("debt", "--add", "--evergreen", "--area", "API", "--description", "Synthetic debt"))
        self.assertIn("| [e] | TD-0001 |", register.read_text(encoding="utf-8"))
        self.assertIn("## Customer lifecycle", register.read_text(encoding="utf-8"))
        self.assertEqual(register.read_text(encoding="utf-8").count("- [e]"), 1)

    def test_planning_and_execution_plan_keep_arbitrary_table_labels_during_sync(self):
        self.story()
        self.success(self.scaffold("planning"))
        planning = self.docs / "planning.md"
        custom_planning = "| A | B | C | D |"
        planning.write_text(planning.read_text(encoding="utf-8").replace("| Status | Story | Short Description | Depends On |", custom_planning), encoding="utf-8")
        proposal = self.root / "proposal.json"
        proposal.write_text(json.dumps([{"story": "APP-DEMO-001", "next_delivery": "Synthetic delivery", "conditions": "None"}]), encoding="utf-8")
        result = self.run_cli("project-story-planning", "manage_execution_plan.py", "APP-DEMO", "--project-root", self.project,
                              "--mode", "create", "--proposal", proposal, "--updated-by", "Test agent")
        self.success(result)
        plan = self.docs / "execution_plan.md"
        custom_plan = "| One | Two | Three | Four | Five |"
        plan.write_text(plan.read_text(encoding="utf-8").replace("| Priority | Story | Status | Next delivery and reason for position | Prerequisites / coordination |", custom_plan), encoding="utf-8")
        tasklist = self.docs / "APP-DEMO-001/02_tasklist.md"
        tasklist.write_text(tasklist.read_text(encoding="utf-8").replace("| [ ] | F01T01 |", "| [~] | F01T01 |"), encoding="utf-8")
        self.success(self.scaffold("planning", "--updated-by", "Test agent"))
        self.assertIn(custom_planning, planning.read_text(encoding="utf-8"))
        self.assertIn(custom_plan, plan.read_text(encoding="utf-8"))
        self.assertIn("| APP-DEMO-001 | [~] |", plan.read_text(encoding="utf-8"))
        legend = "<!-- jumpyspec:section plan.legend -->\n## Customer legend\n\n- [~] Started work\n\n"
        plan.write_text(plan.read_text(encoding="utf-8").replace("<!-- jumpyspec:table plan.order", legend + "<!-- jumpyspec:table plan.order", 1), encoding="utf-8")
        self.success(self.run_cli("project-story-planning", "manage_execution_plan.py", "APP-DEMO", "--project-root", self.project,
                                  "--mode", "validate"))

    def test_issue_documents_without_schema_are_reported_as_not_managed(self):
        self.story("it")
        self.issue("Issue precedente")
        register = self.docs / "_issues/00_issues.md"
        old = self.docs / "_issues/ISS-0001.md"
        good_register = register.read_text(encoding="utf-8")
        old.write_text(strip_schema(old.read_text(encoding="utf-8")), encoding="utf-8")
        before = self.snapshot()
        result = self.update(old)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ISS-0001.md: Document not managed", result.stderr)
        self.assertEqual(self.snapshot(), before)
        register.write_text(strip_schema(good_register), encoding="utf-8")
        before = self.snapshot()
        result = self.scaffold("issues", "--add", "--title", "New issue", "--area", "API", "--language", "en")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not managed", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_invalid_explicit_contract_never_falls_back_or_writes(self):
        self.story()
        self.issue()
        detail = self.docs / "_issues/ISS-0001.md"
        register = detail.parent / "00_issues.md"
        good_detail, good_register = detail.read_text(encoding="utf-8"), register.read_text(encoding="utf-8")
        tag = "<!-- jumpyspec:field issue.state -->"
        variants = [
            (good_detail.replace("jumpyspec.document/v1", "jumpyspec.document/v999"), good_register),
            (good_detail.replace(tag, tag + "\n" + tag), good_register),
            (good_detail.replace(tag, tag + "\nInvalid target."), good_register),
            (good_detail.replace(tag + "\n", ""), good_register),
            (good_detail, good_register.replace("state,id,title,area,severity,origin,links,outcome", "id,state,title,area,severity,origin,links,outcome")),
            (good_detail, good_register.replace("| State | ID | Title | Area | Severity | Origin | Stories / tasks / TD | Outcome |", "| State | ID |")),
        ]
        for changed_detail, changed_register in variants:
            with self.subTest(detail=changed_detail != good_detail, register=changed_register != good_register):
                detail.write_text(changed_detail, encoding="utf-8")
                register.write_text(changed_register, encoding="utf-8")
                before = self.snapshot()
                self.assertNotEqual(self.update(detail).returncode, 0)
                self.assertEqual(self.snapshot(), before)

    def test_missing_objective_identifier_does_not_rebuild_planning_from_its_label(self):
        self.story()
        self.success(self.scaffold("planning"))
        overview = self.docs / "APP-DEMO-001/00_overview.md"
        overview.write_text(overview.read_text(encoding="utf-8").replace("<!-- jumpyspec:section story.objective -->\n", ""), encoding="utf-8")
        before = self.snapshot()
        result = self.scaffold("planning")
        self.success(result)
        self.assertIn("APP-DEMO-001: Missing semantic section: story.objective; existing row preserved", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_marker_in_a_detail_without_schema_is_not_read(self):
        self.story()
        self.issue()
        detail = self.docs / "_issues/ISS-0001.md"
        content = re.sub(r"(?m)^document-schema:.*\n", "", detail.read_text(encoding="utf-8"))
        content = content.replace("<!-- jumpyspec:field issue.state -->", "<!-- jumpyspec:field issue.state --> invalid extra declaration")
        detail.write_text(content, encoding="utf-8")
        before = self.snapshot()
        result = self.update(detail)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not managed", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_crlf_issue_annotations_keep_one_current_assessment_and_original_evidence(self):
        self.story()
        self.issue()
        detail = self.docs / "_issues/ISS-0001.md"
        register = detail.parent / "00_issues.md"
        for path in (detail, register):
            content = path.read_text(encoding="utf-8")
            if path == detail:
                content = content.replace("## Triage\n", "## Triage\n\n- Proof: expected=2, actual=1.\n")
            path.write_bytes(content.replace("\n", "\r\n").encode())
        self.success(self.update(detail))
        self.success(self.update(detail, "not-started"))
        content = detail.read_bytes()
        self.assertEqual(content.count(b"<!-- jumpyspec:note issue.correction -->"), 1)
        # History: the template's initial note and the first assessment.
        self.assertEqual(content.count(b"<!-- jumpyspec:note issue.correction.history -->"), 2)
        self.assertIn(b"- Proof: expected=2, actual=1.\r\n", content)
        self.assertNotIn(b"\n", content.replace(b"\r\n", b""))

    def test_documents_without_schema_are_never_updated(self):
        for index, language in enumerate(("en", "it")):
            with self.subTest(language=language):
                self.project = self.root / f"legacy project {index}"
                self.project.mkdir()
                self.docs = self.project / "_docs/APP-DEMO"
                self.story(language)
                self.issue()
                self.success(self.scaffold("debt", "--add", "--area", "API", "--description", "Earlier debt"))
                self.success(self.scaffold("planning"))
                proposal = self.root / "legacy-proposal.json"
                proposal.write_text(json.dumps([{"story": "APP-DEMO-001", "next_delivery": "Synthetic delivery", "conditions": "None"}]), encoding="utf-8")
                self.success(self.run_cli("project-story-planning", "manage_execution_plan.py", "APP-DEMO", "--project-root", self.project,
                                          "--mode", "create", "--proposal", proposal, "--updated-by", "Test agent"))
                for path in self.docs.rglob("*.md"):
                    path.write_text(strip_schema(path.read_text(encoding="utf-8")), encoding="utf-8")
                before = self.snapshot()
                for result in (self.scaffold("issues", "--add", "--title", "Later issue", "--area", "API", "--language", language),
                               self.scaffold("debt", "--add", "--area", "API", "--description", "Later debt", "--language", language),
                               self.update(self.docs / "_issues/ISS-0001.md"),
                               self.scaffold("planning", "--updated-by", "Test agent", "--language", language)):
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("not managed", result.stderr)
                self.assertEqual(self.snapshot(), before)

if __name__ == "__main__":
    unittest.main()
