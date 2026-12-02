from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).parents[2] / "skills/project-story-planning/scripts"
TABLE = "<!-- jumpyspec:table plan.order priority,story,state,delivery,conditions -->\n| Priorita | Storia | Stato | Prossima consegna e motivo della posizione | Prerequisiti / coordinamento |\n| --- | --- | --- | --- | --- |\n"
V1 = "<!--\nlanguage: it\ndocument-schema: jumpyspec.document/v1\n-->\n"
REGISTRY = V1 + "# Planning\n\nNota manuale.\n\n<!-- jumpyspec:table story.register state,story,description,dependencies -->\n| Status | Story | Short Description | Depends On |\n| --- | --- | --- | --- |\n"
OVERVIEW = V1 + "# Overview\n\n<!-- jumpyspec:section story.objective -->\n## Obiettivo\n\nEsempio.\n"
HEADER = "<!--\nfile: execution_plan.md\ndate: 2025-01-02\nauthor: PO originale\nupdated: 2025-01-02T12:30:00+01:00\nupdated_by: PO originale\nlanguage: it\ndocument-schema: jumpyspec.document/v1\ndescription: Piano di esecuzione delle storie\n-->\n# Piano\n\n[Planning](planning.md)\n\n"


class ExecutionPlanTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.docs_root = self.root / "_docs/AREA"
        self.docs = self.docs_root / "APP-BE"
        self.docs.mkdir(parents=True)
        self.planning = self.docs / "planning.md"
        self.plan = self.docs / "execution_plan.md"
        self.proposal = self.root / "proposal.json"

    def story(self, number, status="[ ]", *, archive=False):
        code = f"APP-BE-{number:03d}"
        parent = self.docs / "_archive/stories" if archive else self.docs
        path = parent / code
        path.mkdir(parents=True)
        (path / "02_tasklist.md").write_text(
            V1 + "# Tasklist\n\n<!-- jumpyspec:section story.phase.F01 -->\n## Fase 01 (F01)\n\n"
            "<!-- jumpyspec:table story.tasks.F01 state,task,description,dependencies,commits -->\n"
            f"| Status | Task | Description | Depends On | Commit |\n| --- | --- | --- | --- | --- |\n| {status} | F01T01 | Lavoro | - | - |\n", encoding="utf-8")
        (path / "03_decision.md").write_text(V1 + "# Decisioni\n\nVincoli locali da verificare.\n", encoding="utf-8")
        return code

    def setup_registry(self, states):
        self.planning.write_text(REGISTRY + "".join(f"| {state} | {code} | Manuale {code} | - |\n" for code, state in states.items()) + "\n## Note\n\nConservare anche questa sezione.\n", encoding="utf-8")

    def setup_plan(self, codes, statuses=None, deliveries=None, conditions=None, legacy=False):
        header = HEADER
        if legacy:
            header = "\n".join(line for line in header.split("\n") if not line.startswith(("updated:", "updated_by:")))
        rows = "".join(f"| {i} | {code} | {(statuses or {}).get(code, '[ ]')} | {(deliveries or {}).get(code, 'Consegna manuale')} | {(conditions or {}).get(code, '-')} |\n" for i, code in enumerate(codes, 1))
        self.plan.write_text(header + TABLE + rows, encoding="utf-8")
        # Existing plans normally have this backlink.
        self.planning.write_text(self.planning.read_text(encoding="utf-8").replace("# Planning\n", "# Planning\n\n[Piano](execution_plan.md)\n"), encoding="utf-8")

    def run_cli(self, *args, integrated=False, explicit_root=True):
        script = "update_planning.py" if integrated else "manage_execution_plan.py"
        location = ["--docs-root", str(self.docs_root)] if explicit_root else ["--project-root", str(self.root)]
        return subprocess.run([sys.executable, str(SCRIPTS / script), "APP-BE", *location, "--language", "it", *args], capture_output=True, text=True)

    def snapshot(self):
        return {p.relative_to(self.root): (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob("*") if p.is_file()}

    def test_creation_requires_explicit_proposal_and_uses_its_order(self):
        a, b = self.story(1), self.story(2)
        self.setup_registry({a: "[ ]", b: "[ ]"})
        result = self.run_cli("--mode", "create", "--updated-by", "Codex")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.plan.exists())
        self.proposal.write_text(json.dumps([
            {"story": code, "next_delivery": "Verifica prioritaria" if code == b else "Consegna successiva", "conditions": "-"} for code in (b, a)
        ]), encoding="utf-8")
        before = self.snapshot()
        args = ("--mode", "create", "--proposal", str(self.proposal), "--author", "PO", "--updated-by", "Codex")
        preview = self.run_cli(*args, "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("+| 1 | " + b, preview.stdout)
        self.assertEqual(self.snapshot(), before)
        result = self.run_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        content = self.plan.read_text(encoding="utf-8")
        self.assertLess(content.index(f"| 1 | {b}"), content.index(f"| 2 | {a}"))
        self.assertIn("author: PO\n", content)
        self.assertIn("updated_by: Codex\n", content)
        timestamp = next(line[9:] for line in content.splitlines() if line.startswith("updated: "))
        self.assertIsNotNone(datetime.fromisoformat(timestamp).utcoffset())
        self.assertEqual(self.planning.read_text(encoding="utf-8").count("](execution_plan.md)"), 1)
        self.assertIn("Conservare anche questa sezione.", self.planning.read_text(encoding="utf-8"))

    def test_noop_sync_validation_and_show_preserve_bytes_and_mtime(self):
        a = self.story(1)
        self.setup_registry({a: "[ ]"})
        self.setup_plan([a])
        before = self.snapshot()
        for args in ((), ("--mode", "validate"), ("--mode", "show"), ("--check",)):
            result = self.run_cli(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.snapshot(), before)
        self.assertIn("readiness requires", result.stderr)

    def test_legacy_creation_fields_preserved_on_effective_update(self):
        a = self.story(1)
        self.setup_registry({a: "[~]"})
        self.setup_plan([a], legacy=True)
        original = self.plan.read_bytes()
        invalid = self.run_cli("--mode", "validate")
        self.assertNotEqual(invalid.returncode, 0)
        self.assertEqual(self.plan.read_bytes(), original)
        result = self.run_cli("--updated-by", "Agente locale")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.plan.read_text(encoding="utf-8")
        self.assertIn("date: 2025-01-02\nauthor: PO originale\n", text)
        self.assertIn("updated_by: Agente locale\n", text)
        self.assertIn(f"| 1 | {a} | [~] | Consegna manuale | - |", text)
        self.assertEqual(text.count("updated:"), 1)

    def test_integrated_sync_updates_states_removes_closed_preserves_rank_and_manual_cells(self):
        a, b, c = self.story(1), self.story(2, "[x]"), self.story(3, "[~]")
        self.setup_registry({a: "[ ]", b: "[ ]", c: "[ ]"})
        manual = r"Verificare contratto A \| B"
        self.setup_plan([c, b, a], deliveries={c: manual}, conditions={c: f"coordinates({a})"})
        source = {p: p.read_bytes() for p in self.docs.glob("APP-BE-*/*.md")}
        before = self.snapshot()
        check = self.run_cli("--check", "--updated-by", "Codex", integrated=True)
        self.assertNotEqual(check.returncode, 0)
        self.assertEqual(self.snapshot(), before)
        result = self.run_cli("--updated-by", "Codex", integrated=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.plan.read_text(encoding="utf-8")
        self.assertIn(f"| 1 | {c} | [~] | {manual}", text)
        self.assertIn(f"| 2 | {a} |", text)
        self.assertNotIn(b, text)
        self.assertIn(f"| [x] | {b}", self.planning.read_text(encoding="utf-8"))
        self.assertIn("Nota manuale.", self.planning.read_text(encoding="utf-8"))
        self.assertEqual({p: p.read_bytes() for p in source}, source)
        before = self.snapshot()
        result = self.run_cli(integrated=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_missing_new_or_reopened_story_blocks_both_writes_until_position_proposed(self):
        a = self.story(1)
        self.setup_registry({a: "[ ]"})
        self.setup_plan([a])
        b = self.story(2, "[x]")
        self.planning.write_text(self.planning.read_text(encoding="utf-8").replace("\n## Note", f"| [r] | {b} | Riaperta | - |\n\n## Note"), encoding="utf-8")
        before = self.snapshot()
        result = self.run_cli("--updated-by", "Codex", integrated=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("agree placement with the PO for: " + b, result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.proposal.write_text(json.dumps([{"story": code, "next_delivery": "Ripresa concordata", "conditions": "-"} for code in (b, a)]), encoding="utf-8")
        result = self.run_cli("--proposal", str(self.proposal), "--updated-by", "Codex")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"| 1 | {b} | [r]", self.plan.read_text(encoding="utf-8"))

    def test_new_story_can_be_registered_and_positioned_in_one_reviewable_sync(self):
        a = self.story(1)
        self.setup_registry({a: "[ ]"})
        self.setup_plan([a])
        b = self.story(2)
        before = self.snapshot()
        result = self.run_cli("--updated-by", "Codex", integrated=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b, result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.proposal.write_text(json.dumps([{"story": code, "next_delivery": "Posizione motivata dal PO", "conditions": "-"} for code in (b, a)]), encoding="utf-8")
        args = ("--execution-proposal", str(self.proposal), "--updated-by", "Codex")
        before = self.snapshot()
        result = self.run_cli(*args, "--dry-run", integrated=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot(), before)
        result = self.run_cli(*args, integrated=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"| 1 | {b}", self.plan.read_text(encoding="utf-8"))
        self.assertIn(f"| [ ] | {b}", self.planning.read_text(encoding="utf-8"))

    def test_suspended_evergreen_and_explicit_resume_never_mutate_tasks(self):
        a, b = self.story(1, "[~]"), self.story(2, "[x]")
        self.setup_registry({a: "[s]", b: "[e]"})
        self.setup_plan([a, b])
        task = (self.docs / a / "02_tasklist.md").read_bytes()
        result = self.run_cli("--updated-by", "Codex", integrated=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"| 1 | {a} | [s]", self.plan.read_text(encoding="utf-8"))
        self.assertIn(f"| 2 | {b} | [e]", self.plan.read_text(encoding="utf-8"))
        self.assertIn("suspended", result.stderr)
        self.assertEqual((self.docs / a / "02_tasklist.md").read_bytes(), task)
        self.planning.write_text(self.planning.read_text(encoding="utf-8").replace(f"| [s] | {a}", f"| [~] | {a}"), encoding="utf-8")
        result = self.run_cli("--updated-by", "Codex", integrated=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"| 1 | {a} | [~]", self.plan.read_text(encoding="utf-8"))

    def test_archive_removal_and_historical_task_reference_are_read_only(self):
        a, b = self.story(1), self.story(2, "[x]")
        archive = self.docs / "_archive/stories"
        archive.mkdir(parents=True)
        (self.docs / b).rename(archive / b)
        self.setup_registry({a: "[ ]", b: "[a]"})
        self.setup_plan([b, a], conditions={a: f"requires({b}.F01T01); [esito](_archive/stories/{b}/03_decision.md)"})
        archived = {p: p.read_bytes() for p in archive.rglob("*") if p.is_file()}
        result = self.run_cli("--updated-by", "Codex")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"| 1 | {a}", self.plan.read_text(encoding="utf-8"))
        self.assertEqual({p: p.read_bytes() for p in archived}, archived)

    def test_dependency_cycles_are_distinct_from_coordination_and_specific_tasks(self):
        a, b = self.story(1), self.story(2)
        self.setup_registry({a: "[ ]", b: "[ ]"})
        self.setup_plan([a, b], conditions={a: f"requires({b})", b: f"requires({a})"})
        before = self.snapshot()
        result = self.run_cli("--mode", "validate")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Cycle", result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.plan.write_text(self.plan.read_text(encoding="utf-8").replace("requires(", "coordinates("), encoding="utf-8")
        result = self.run_cli("--mode", "validate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("readiness requires", result.stderr)
        self.plan.unlink()
        # Setup keeps a single backlink when rerun.
        self.planning.write_text(self.planning.read_text(encoding="utf-8").replace("[Piano](execution_plan.md)\n", ""), encoding="utf-8")
        self.setup_plan([a, b], deliveries={a: f"delivery({a}.F01T01)", b: f"delivery({b}.F01T01)"}, conditions={a: f"requires({b}.F01T01)", b: f"requires({a}.F01T01)"})
        result = self.run_cli("--mode", "validate")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Cycle", result.stderr)

    def test_unresolved_and_unverifiable_dependencies_are_never_declared_ready(self):
        a, b = self.story(1), self.story(2)
        self.setup_registry({a: "[ ]", b: "[e]"})
        self.setup_plan([a, b], statuses={b: "[e]"}, conditions={a: f"requires({b})"})
        result = self.run_cli("--mode", "validate")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Evergreen", result.stderr)
        self.plan.write_text(self.plan.read_text(encoding="utf-8").replace(f"requires({b})", f"requires({b}.F01T01)"), encoding="utf-8")
        result = self.run_cli("--mode", "validate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("unmet prerequisite", result.stderr)
        self.plan.write_text(self.plan.read_text(encoding="utf-8").replace(".F01T01)", ".F99T99)"), encoding="utf-8")
        before = self.snapshot()
        result = self.run_cli("--updated-by", "Codex")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.snapshot(), before)

    def test_invalid_formats_links_metadata_and_coverage_never_write(self):
        a = self.story(1)
        self.setup_registry({a: "[ ]"})
        self.setup_plan([a])
        original = self.plan.read_text(encoding="utf-8")
        malformed = [
            original + "\n## Manutenzione\nNon ammessa.\n",
            original.replace("date: 2025-01-02\n", ""),
            original.replace("T12:30:00+01:00", "T12:30:00"),
            original.replace("| 1 |", "| 2 |"),
            original + f"| 2 | {a} | [ ] | Duplicato | - |\n",
            original.replace("Consegna manuale", "[Link](mancante.md)"),
            original.replace("Consegna manuale", f"[Link]({a}/02_tasklist.md#inesistente)"),
            original.replace(a, "APP-BE-999"),
        ]
        for content in malformed:
            with self.subTest(content=content):
                self.plan.write_text(content, encoding="utf-8")
                before = self.snapshot()
                result = self.run_cli("--updated-by", "Codex", integrated=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.snapshot(), before)

    def test_identity_required_only_for_effective_change_and_no_creation_by_normal_sync(self):
        a = self.story(1)
        self.setup_registry({a: "[ ]"})
        result = self.run_cli(integrated=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.plan.exists())
        self.setup_plan([a], statuses={a: "[~]"})
        before = self.snapshot()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--updated-by", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_default_and_legacy_project_root_layouts(self):
        a = self.story(1)
        self.setup_registry({a: "[ ]"})
        self.setup_plan([a])
        result = self.run_cli("--mode", "validate", "--project-root", str(self.docs), explicit_root=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.root / "_docs/APP-BE"
        self.docs.rename(target)
        result = self.run_cli("--mode", "validate", explicit_root=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_imports_synthetic_reference_in_isolation_preserving_all_25_priorities(self):
        fixture = Path(__file__).with_name("fixtures") / "execution_plan_reference.md"
        source_text = fixture.read_text(encoding="utf-8")
        docs = self.docs_root / "APP-DEMO"
        source = docs / "_planning/execution_plan.md"
        source.parent.mkdir(parents=True)
        source.write_text(source_text, encoding="utf-8")
        rows = [line for line in source_text.splitlines() if re.match(r"\| \d+ \|", line)]
        codes = [re.search(r"APP-DEMO-\d{3}", line)[0] for line in rows]
        self.assertEqual(len(codes), 25)
        states = [re.search(r"`(\[[ ~ers]\])`", line)[1] for line in rows]
        for code in codes:
            folder = docs / code
            folder.mkdir()
            (folder / "00_overview.md").write_text(OVERVIEW, encoding="utf-8")
        planning = docs / "planning.md"
        registry = REGISTRY.replace("# Planning\n", "# Planning\n\nOrdine proposto: [piano](./_planning/execution_plan.md).\n")
        planning.write_text(registry + "".join(f"| {status} | {code} | Manuale | - |\n" for code, status in zip(codes, states)), encoding="utf-8")
        before = self.snapshot()
        command = [sys.executable, str(SCRIPTS / "manage_execution_plan.py"), "APP-DEMO", "--docs-root", str(self.docs_root), "--mode", "create", "--from-plan", str(source), "--updated-by", "Codex"]
        preview = subprocess.run([*command, "--dry-run"], text=True, capture_output=True)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(self.snapshot(), before)
        result = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        imported = docs / "execution_plan.md"
        text = imported.read_text(encoding="utf-8")
        expected_rows = [line.replace("](../", "](") for line in rows]
        actual_rows = [line for line in text.splitlines() if re.match(r"\| \d+ \|", line)]
        self.assertEqual(actual_rows, expected_rows)
        self.assertEqual(source.read_text(encoding="utf-8"), source_text)
        self.assertEqual(source.stat().st_mtime_ns, before[source.relative_to(self.root)][1])
        self.assertIn("date: 2026-11-18\nauthor: Codex\n", text)
        self.assertNotIn("./_planning/execution_plan.md", planning.read_text(encoding="utf-8"))
        self.assertEqual(planning.read_text(encoding="utf-8").count("](execution_plan.md)"), 1)
        before = self.snapshot()
        result = subprocess.run([sys.executable, str(SCRIPTS / "manage_execution_plan.py"), "APP-DEMO", "--docs-root", str(self.docs_root), "--mode", "validate"], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_reordering_existing_plan_preserves_story_labels_and_status_style(self):
        a, b = self.story(1), self.story(2)
        self.setup_registry({a: "[ ]", b: "[~]"})
        self.setup_plan([a, b], statuses={a: "`[ ]`", b: "`[ ]`"})
        (self.docs / a / "00_overview.md").write_text(OVERVIEW, encoding="utf-8")
        self.plan.write_text(self.plan.read_text(encoding="utf-8").replace(f"| {a} |", f"| [{a}]({a}/00_overview.md) — Titolo manuale |"), encoding="utf-8")
        self.proposal.write_text(json.dumps([{"story": code, "next_delivery": "Consegna manuale", "conditions": "-"} for code in (b, a)]), encoding="utf-8")
        result = self.run_cli("--proposal", str(self.proposal), "--updated-by", "Codex")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"| 1 | {b} | `[~]` |", self.plan.read_text(encoding="utf-8"))
        self.assertIn(f"| 2 | [{a}]({a}/00_overview.md) — Titolo manuale | `[ ]` |", self.plan.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
