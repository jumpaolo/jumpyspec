"""Contextual issue updates: no blanket conversion or inference from confirmation or labels."""
from __future__ import annotations

from pathlib import Path
import os
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).parents[2] / "skills/project-issue-tracker/scripts"
LEGACY_LEGEND = """### Stati

| Marker | Stato | Significato |
| --- | --- | --- |
| `[ ]` | Segnalata | Fatto da verificare. |
| `[~]` | Confermata | Difetto riprodotto, in attesa di correzione. |
| `[a]` | Archiviata | Dettaglio terminale in archivio. |
"""
V1 = "<!--\nlanguage: it\ndocument-schema: jumpyspec.document/v1\n-->\n"
# A v1 register that keeps an earlier legend: the labels are not read.
REGISTER_HEAD = V1 + "<!-- jumpyspec:section issue.states -->\n" + LEGACY_LEGEND
TABLE = """## Registro

<!-- jumpyspec:table issue.register state,id,title,area,severity,origin,links,outcome -->
| Stato | ID | Titolo | Area | Severita | Origine | Storie / task / TD | Esito |
| --- | --- | --- | --- | --- | --- | --- | --- |
"""
EVIDENCE = "- Conferma del difetto: riprodotto nel caso sintetico A.\n- Evidenze della conferma: output `expected=2, actual=1`.\n"
FOOTER = "\n## Note storiche\n\nContenuto da preservare integralmente.\n"


def row(code: str, marker: str = "[~]", target: str | None = None) -> str:
    return (f"| `{marker}` | [{code}]({target or code + '.md'}) | Esempio | API \\| UI "
            "| Media | Caso sintetico | - | Riprodotta; evidenza caso A |\n")


class IssueStatusTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.docs = self.root / "_docs/APP-DEMO"
        self.issues = self.docs / "_issues"
        self.issues.mkdir(parents=True)
        self.register = self.issues / "00_issues.md"

    def scaffold(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "scaffold_issues.py"),
             "APP-DEMO", "--project-root", str(self.root), "--language", "it", *args],
            capture_output=True, text=True, check=False,
        )

    def update(self, detail: Path, state: str, context: str = "Nessun fix iniziato.") -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "update_issue_status.py"), str(detail),
             "--work-state", state, "--context", context],
            capture_output=True, text=True, check=False,
        )

    def legacy(self, marker: str = "[~]", label: str = "Confermata", triage: str = EVIDENCE) -> Path:
        detail = self.issues / "ISS-0001.md"
        detail.write_text(V1 + f"# ISS-0001 - Esempio\n\n<!-- jumpyspec:field issue.state -->\n- **Stato**: `{marker}` {label}\n\n"
                          f"<!-- jumpyspec:section issue.triage -->\n## Triage\n\n{triage}\n## Note\n\nStorico non eliminabile.\n",
                          encoding="utf-8")
        self.register.write_text(REGISTER_HEAD + "\n" + TABLE + row("ISS-0001", marker) + FOOTER, encoding="utf-8")
        return detail

    def snapshot(self) -> dict[Path, tuple[bytes, int]]:
        return {p: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.docs.rglob("*") if p.is_file()}

    def assert_pair(self, detail: Path, marker: str, label: str) -> None:
        # The field name stays as written: Stato in an earlier document, State in a new one.
        self.assertRegex(detail.read_text(encoding="utf-8"), rf"(?m)^- \*\*(?:Stato|State)\*\*: `{re.escape(marker)}` {label}$")
        matching = [line for line in self.register.read_text(encoding="utf-8").splitlines()
                    if f"[{detail.stem}]" in line]
        self.assertEqual(len(matching), 1)
        self.assertTrue(matching[0].startswith(f"| `{marker}` |"), matching)

    def test_new_issue_starts_todo_with_separate_confirmation_and_evidence(self) -> None:
        result = self.scaffold("--add", "--title", "Esempio", "--area", "API")
        self.assertEqual(result.returncode, 0, result.stderr)
        detail = self.issues / "ISS-0001.md"
        self.assert_pair(detail, "[ ]", "To do")
        self.assertIn("Defect confirmation: to verify.", detail.read_text(encoding="utf-8"))
        self.assertIn("Confirmation evidence: to be collected.", detail.read_text(encoding="utf-8"))
        register = self.register.read_text(encoding="utf-8")
        self.assertIn("| `[~]` | In progress | Corrective work actually started;", register)
        self.assertNotIn("| Confermata |", register)

    def test_initialization_never_relabels_existing_registry_or_details(self) -> None:
        self.legacy()
        before = self.snapshot()
        result = self.scaffold()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_new_issues_in_legacy_registry_keep_history_and_scope_only_new_ids(self) -> None:
        self.legacy()
        old_detail = (self.issues / "ISS-0001.md").read_bytes()
        for expected in ("ISS-0002", "ISS-0003"):
            result = self.scaffold("--add", "--title", "Nuova", "--area", "API")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_pair(self.issues / f"{expected}.md", "[ ]", "To do")
        register = self.register.read_text(encoding="utf-8")
        self.assertTrue(register.startswith(REGISTER_HEAD))
        self.assertIn(row("ISS-0001"), register)
        self.assertIn(FOOTER, register)
        self.assertLess(register.index("[ISS-0003]"), register.index("## Note storiche"))
        self.assertEqual(register.count("## State compatibility"), 1)
        scope = register.split("## State compatibility")[1]
        self.assertNotIn("- ISS-0001\n", scope)
        self.assertIn("- ISS-0002\n", scope)
        self.assertIn("- ISS-0003\n", scope)
        self.assertEqual((self.issues / "ISS-0001.md").read_bytes(), old_detail)

    def test_historical_confirmed_without_work_becomes_todo_and_keeps_the_evidence(self) -> None:
        detail = self.legacy()
        result = self.update(detail, "not-started", "Riprodotta e assegnata; nessun intervento avviato.")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_pair(detail, "[ ]", "To do")
        content = detail.read_text(encoding="utf-8")
        self.assertIn(EVIDENCE, content)
        self.assertIn("Correction work: not started.", content)
        self.assertIn("Riprodotta e assegnata; nessun intervento avviato.", content)
        self.assertIn(row("ISS-0001", "[ ]"), self.register.read_text(encoding="utf-8"))
        self.assertTrue(self.register.read_text(encoding="utf-8").startswith(REGISTER_HEAD))

    def test_the_visible_state_label_is_never_read(self) -> None:
        detail = self.legacy(triage="- Da completare.\n")
        result = self.update(detail, "not-started")
        self.assertEqual(result.returncode, 0, result.stderr)
        triage = detail.read_text(encoding="utf-8").split("## Triage")[1].split("## Note")[0]
        self.assertNotIn("Confermata", triage, "no note is derived from the label")
        self.assertIn("- Da completare.", triage)

    def test_historical_confirmed_with_actual_work_becomes_in_progress(self) -> None:
        detail = self.legacy(triage=EVIDENCE + "- Patch correttiva iniziata sul parser.\n")
        result = self.update(detail, "started", "Patch del parser avviata sul branch della correzione.")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_pair(detail, "[~]", "In progress")
        self.assertIn(EVIDENCE, detail.read_text(encoding="utf-8"))
        self.assertIn("Patch correttiva iniziata sul parser.", detail.read_text(encoding="utf-8"))
        self.assertIn("Correction work: actually started.", detail.read_text(encoding="utf-8"))

    def test_new_confirmed_assigned_or_planned_remains_todo_until_actual_work(self) -> None:
        result = self.scaffold("--add", "--title", "Esempio", "--area", "API")
        self.assertEqual(result.returncode, 0, result.stderr)
        detail = self.issues / "ISS-0001.md"
        for reason in ("Confermato nel caso A.", "Assegnato alla persona incaricata.", "Pianificato per domani."):
            with self.subTest(reason=reason):
                content = detail.read_text(encoding="utf-8").replace(
                    "- Defect confirmation: to verify.\n- Confirmation evidence: to be collected.\n", EVIDENCE)
                detail.write_text(content + "\n- " + reason + "\n", encoding="utf-8")
                result = self.update(detail, "not-started", reason + " Nessuna correzione iniziata.")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_pair(detail, "[ ]", "To do")
                self.assertIn(EVIDENCE, detail.read_text(encoding="utf-8"))
                self.assertNotIn("## State compatibility", self.register.read_text(encoding="utf-8"))

    def test_new_work_and_subsequent_assessment_keep_previous_context_as_history(self) -> None:
        result = self.scaffold("--add", "--title", "Esempio", "--area", "API")
        self.assertEqual(result.returncode, 0, result.stderr)
        detail = self.issues / "ISS-0001.md"
        for state, context in (("not-started", "Difetto confermato, nessun lavoro iniziato."),
                               ("started", "Correzione avviata sul parser.")):
            result = self.update(detail, state, context)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_pair(detail, "[~]", "In progress")
        content = detail.read_text(encoding="utf-8")
        self.assertIn("Correction work previous (historical): not started.", content)
        self.assertIn("Difetto confermato, nessun lavoro iniziato.", content)
        self.assertEqual(content.count("- Correction work:"), 1)
        self.assertIn("Correzione avviata sul parser.", content)
        self.assertNotIn("## State compatibility", self.register.read_text(encoding="utf-8"))

    def test_unknown_or_missing_context_is_reported_without_any_write(self) -> None:
        detail = self.legacy(triage="- Difetto confermato; lavoro non documentato.\n")
        before = self.snapshot()
        for state, context, message in (("unknown", "Non e chiaro se sia iniziato.", "Uncertain"),
                                        ("started", " \n ", "context/evidence")):
            with self.subTest(state=state):
                result = self.update(detail, state, context)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertEqual(self.snapshot(), before)

    def test_mixed_registry_updates_one_pair_preserving_other_rows_and_archive(self) -> None:
        detail = self.legacy()
        old = self.issues / "ISS-0002.md"
        old.write_text("- **Stato**: `[~]` Confermata\n\nLavoro non documentato.\n", encoding="utf-8")
        archive = self.docs / "_archive/issues/ISS-0003.md"
        archive.parent.mkdir(parents=True)
        archive.write_text("- **Stato**: `[x]` Risolta\n\nVerifica conservata.\n", encoding="utf-8")
        rows = row("ISS-0002") + row("ISS-0003", "[a]", "../_archive/issues/ISS-0003.md")
        self.register.write_text(self.register.read_text(encoding="utf-8").replace(FOOTER, rows + FOOTER), encoding="utf-8")
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in (old, archive)}
        result = self.update(detail, "not-started")
        self.assertEqual(result.returncode, 0, result.stderr)
        register = self.register.read_text(encoding="utf-8")
        self.assertIn(rows, register)
        self.assertIn(FOOTER, register)
        self.assertIn("- ISS-0001\n", register)
        self.assertNotIn("- ISS-0002\n", register)
        self.assertNotIn("- ISS-0003\n", register)
        self.assertEqual({p: (p.read_bytes(), p.stat().st_mtime_ns) for p in before}, before)
        # A later insertion stays inside the table and does not extend scope to old rows.
        result = self.scaffold("--add", "--title", "Nuova", "--area", "API")
        self.assertEqual(result.returncode, 0, result.stderr)
        register = self.register.read_text(encoding="utf-8")
        self.assertIn("- ISS-0004\n", register)
        self.assertEqual(register.count("- ISS-0001\n"), 1)
        self.assertLess(register.index("[ISS-0004]"), register.index("## Note storiche"))

    def test_inconsistent_or_ambiguous_pair_is_not_overwritten(self) -> None:
        for problem in ("marker", "duplicate", "wrong-link", "triage"):
            with self.subTest(problem=problem):
                detail = self.legacy()
                content = self.register.read_text(encoding="utf-8")
                if problem == "marker":
                    content = content.replace(row("ISS-0001"), row("ISS-0001", "[ ]"))
                elif problem == "duplicate":
                    content = content.replace(FOOTER, row("ISS-0001") + FOOTER)
                elif problem == "wrong-link":
                    content = content.replace(
                        "[ISS-0001](ISS-0001.md)", "[ISS-0001](ISS-0002.md)")
                else:
                    detail.write_text(detail.read_text(encoding="utf-8")
                                      + "\n<!-- jumpyspec:section issue.triage -->\n## Triage\n\nDuplicato.\n", encoding="utf-8")
                self.register.write_text(content, encoding="utf-8")
                before = self.snapshot()
                result = self.update(detail, "not-started")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.snapshot(), before)

    def test_other_states_and_archives_are_preserved(self) -> None:
        for marker, label in (("[!]", "Da verificare"), ("[>]", "Pianificata / assorbita"),
                              ("[x]", "Risolta"), ("[-]", "Scartata / duplicata"), ("[a]", "Archiviata")):
            with self.subTest(marker=marker):
                detail = self.legacy(marker, label)
                before = self.snapshot()
                result = self.update(detail, "started", "Tentativo non consentito per altri stati.")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.snapshot(), before)
        archive = self.docs / "_archive/issues/ISS-0002.md"
        archive.parent.mkdir(parents=True)
        archive.write_text("- **Stato**: `[x]` Risolta\n", encoding="utf-8")
        before = self.snapshot()
        result = self.update(archive, "not-started")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("archives", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_historical_label_is_updated_but_missing_triage_or_schema_is_not(self) -> None:
        detail = self.legacy("[ ]", "Segnalata")
        result = self.update(detail, "started", "Correzione iniziata sul caso sintetico.")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_pair(detail, "[~]", "In progress")
        self.assertIn("## Triage\n\n- Correction work:", detail.read_text(encoding="utf-8"))
        for broken, message in (
                (V1 + "<!-- jumpyspec:field issue.state -->\n- **Stato**: `[ ]` Segnalata\n\n## Evidenze\n\nProva.\n",
                 "Missing semantic section: issue.triage"),
                ("- **Stato**: `[ ]` Segnalata\n\n## Triage\n\nProva.\n", "not managed")):
            with self.subTest(message=message):
                self.legacy("[ ]", "Segnalata")
                detail.write_text(broken, encoding="utf-8")
                before = self.snapshot()
                result = self.update(detail, "started", "Correzione iniziata sul caso sintetico.")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertEqual(self.snapshot(), before)

    def test_crlf_historical_rows_and_evidence_are_not_normalized(self) -> None:
        detail = self.legacy()
        other_row = row("ISS-0002")
        self.register.write_text(self.register.read_text(encoding="utf-8").replace(FOOTER, other_row + FOOTER), encoding="utf-8")
        for path in (detail, self.register):
            # Normalize first: on Windows the fixture may already be written with CRLF.
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        result = self.update(detail, "not-started")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(EVIDENCE.replace("\n", "\r\n").encode(), detail.read_bytes())
        self.assertIn(other_row.replace("\n", "\r\n").encode(), self.register.read_bytes())
        self.assertTrue(self.register.read_bytes().startswith(REGISTER_HEAD.replace("\n", "\r\n").encode()))

    def test_failed_register_write_restores_detail_and_removes_staging_files(self) -> None:
        detail = self.legacy()
        before = {p: p.read_bytes() for p in (detail, self.register)}
        sys.path.insert(0, str(SCRIPTS))
        try:
            updater = runpy.run_path(str(SCRIPTS / "update_issue_status.py"))
        finally:
            sys.path.pop(0)
        real_replace = os.replace
        calls = 0

        def fail_second_replace(source: Path, target: Path) -> None:
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("Simulated register write failure")
            real_replace(source, target)

        with patch.object(updater["os"], "replace", side_effect=fail_second_replace):
            with self.assertRaisesRegex(OSError, "Simulated register"):
                updater["update_issue"](detail, "not-started", "Nessuna correzione iniziata.")
        self.assertEqual({p: p.read_bytes() for p in before}, before)
        self.assertEqual(list(self.issues.glob(".issue-status-*")), [])

    def test_malformed_register_does_not_leave_a_new_detail_or_change_history(self) -> None:
        self.legacy()
        self.register.write_text(self.register.read_text(encoding="utf-8").replace("| Stato | ID |", "| Stato | Colonna in piu | ID |"), encoding="utf-8")
        before = self.snapshot()
        result = self.scaffold("--add", "--title", "Nuova", "--area", "API")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
