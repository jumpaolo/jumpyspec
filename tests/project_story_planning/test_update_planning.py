from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (
    Path(__file__).parents[2]
    / "skills/project-story-planning/scripts/update_planning.py"
)

V1 = "<!--\nlanguage: it\ndocument-schema: jumpyspec.document/v1\n-->\n"
HEADER = (
    V1 + "# Planning\n\n"
    "Nota manuale da conservare.\n\n"
    "<!-- jumpyspec:section document.status_convention -->\n"
    "## Convenzione stato\n\n"
    "- [ ] Da fare\n- [~] In corso\n- [x] Completato\n\n"
    "<!-- jumpyspec:table story.register state,story,description,dependencies -->\n"
    "| Status | Story | Short Description | Depends On |\n"
    "| --- | --- | --- | --- |\n"
)


class UpdatePlanningTest(unittest.TestCase):
    def run_script(self, project_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "PRJ-DV", "--project-root", str(project_root), "--language", "it", *args],
            check=False,
            capture_output=True,
            text=True,
        )

    def create_story(
        self, parent: Path, code: str, *statuses: str, dependencies: tuple[str, ...] = (),
    ) -> Path:
        story_dir = parent / code
        story_dir.mkdir(parents=True)
        (story_dir / "00_overview.md").write_text(
            V1 + "# Storia\n\n<!-- jumpyspec:section story.objective -->\n## Obiettivo\nDescrizione dal documento.\n",
            encoding="utf-8",
        )
        dependency_cells = dependencies or ("PRJ-DV-009",) * len(statuses)
        (story_dir / "02_tasklist.md").write_text(
            V1 + "<!-- jumpyspec:section story.phase.F01 -->\n## Fase 01 (F01) - Lavoro\n\n"
            "<!-- jumpyspec:table story.tasks.F01 state,task,description,dependencies,commits -->\n"
            "| Status | Task | Description | Depends On | Commit |\n"
            "| --- | --- | --- | --- | --- |\n"
            + "".join(
                f"| {status} | F01T{index:02d} | Task | {dependency} | - |\n"
                for index, (status, dependency) in enumerate(zip(statuses, dependency_cells, strict=True), 1)
            ),
            encoding="utf-8",
        )
        return story_dir

    def test_new_planning_rows_keep_whole_external_references_and_warn_about_invalid_items(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            mixed = self.create_story(
                docs, "PRJ-DV-001", "[ ]", "[ ]",
                dependencies=(
                    "[PRJ-DV-009.F03T01, PRJ-DV-009.F04, F02T03, F02]",
                    "PRJ-DV-009.F03T01, after review, PRJ-DV-0042, PRJ-DV-009, PRJ-DV-007.F1",
                ),
            ) / "02_tasklist.md"
            prose = self.create_story(
                docs, "PRJ-DV-002", "[ ]", dependencies=("Wait for PRJ-DV-009.F03T01",),
            ) / "02_tasklist.md"
            self.create_story(docs, "PRJ-DV-003", "[ ]", dependencies=("F04, F01T01",))
            original_mixed = mixed.read_bytes()
            original_prose = prose.read_bytes()

            result = self.run_script(root)

            self.assertEqual(result.returncode, 0, result.stderr)
            planning = (docs / "planning.md").read_text(encoding="utf-8")
            self.assertIn(
                "| [ ] | PRJ-DV-001 | Descrizione dal documento. | "
                "PRJ-DV-009.F03T01, PRJ-DV-009.F04, PRJ-DV-0042, PRJ-DV-009 |",
                planning,
            )
            for code in ("PRJ-DV-002", "PRJ-DV-003"):
                self.assertIn(f"| [ ] | {code} | Descrizione dal documento. | - |", planning)
            # The CLI resolves the project root, which can expand a short path on Windows.
            self.assertIn(
                f"{mixed.resolve()}: task F01T02: invalid Depends On items: 'after review', 'PRJ-DV-007.F1'",
                result.stderr,
            )
            self.assertIn(
                f"{prose.resolve()}: task F01T01: invalid Depends On items: 'Wait for PRJ-DV-009.F03T01'",
                result.stderr,
            )
            self.assertEqual(result.stderr.count("invalid Depends On items"), 2)
            self.assertEqual(mixed.read_bytes(), original_mixed)
            self.assertEqual(prose.read_bytes(), original_prose)

    def test_existing_planning_row_keeps_historical_dependency_text_during_status_update(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            story = self.create_story(docs, "PRJ-DV-001", "[~]", dependencies=("PRJ-DV-009, after review",))
            tasklist = story / "02_tasklist.md"
            original_tasklist = tasklist.read_bytes()
            planning = docs / "planning.md"
            row = "| [ ] | PRJ-DV-001 | Manuale | PRJ-DV-008 / pending sign-off |"
            planning.write_text(HEADER + row + "\n", encoding="utf-8")

            result = self.run_script(root)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(row.replace("[ ]", "[~]", 1), planning.read_text(encoding="utf-8"))
            self.assertNotIn("invalid Depends On items", result.stderr)
            self.assertEqual(tasklist.read_bytes(), original_tasklist)

    def test_move_to_archive_preserves_history_across_repeated_syncs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            story = self.create_story(docs, "PRJ-DV-001", "[x]", "[>]", "[-]")
            tasklist = (story / "02_tasklist.md").read_bytes()
            attachment = story / "assets/example.txt"
            attachment.parent.mkdir()
            attachment.write_bytes(b"Allegato da preservare.\n")
            planning = docs / "planning.md"
            planning.write_text(
                HEADER + "| [x] | PRJ-DV-001 | Descrizione manuale | PRJ-DV-007 |\n",
                encoding="utf-8",
            )
            archive = docs / "_archive/stories"
            archive.mkdir(parents=True)
            archived = story.rename(archive / story.name)

            for _ in range(2):
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = planning.read_text(encoding="utf-8")
                self.assertIn("| [a] | PRJ-DV-001 | Descrizione manuale | PRJ-DV-007 |", text)
                self.assertEqual(text.count("- [a] Archived"), 1)
                self.assertIn("Nota manuale da conservare.", text)

            self.assertEqual((archived / "02_tasklist.md").read_bytes(), tasklist)
            self.assertEqual((archived / "assets/example.txt").read_bytes(), b"Allegato da preservare.\n")
            self.assertFalse(story.exists())

            archived.rename(story)
            result = self.run_script(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(
                "| [x] | PRJ-DV-001 | Descrizione manuale | PRJ-DV-007 |",
                planning.read_text(encoding="utf-8"),
            )

    def test_rebuilds_planning_from_archive_in_nested_docs_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs_root = root / "_docs/AREA"
            docs = docs_root / "PRJ-DV"
            archive = docs / "_archive/stories"
            self.create_story(archive, "PRJ-DV-002", "[x]")
            no_tasklist = self.create_story(archive, "PRJ-DV-001")
            (no_tasklist / "02_tasklist.md").unlink()
            self.create_story(archive, "assets", "[x]")
            self.create_story(docs / "_archive/tech_debt", "PRJ-DV-003", "[x]")

            result = self.run_script(root, "--docs-root", str(docs_root))
            self.assertEqual(result.returncode, 0, result.stderr)
            text = (docs / "planning.md").read_text(encoding="utf-8")
            self.assertIn("| [a] | PRJ-DV-001 | Descrizione dal documento. | - |", text)
            self.assertIn("| [a] | PRJ-DV-002 | Descrizione dal documento. | PRJ-DV-009 |", text)
            self.assertLess(text.index("| [a] | PRJ-DV-001"), text.index("| [a] | PRJ-DV-002"))
            self.assertNotIn("| [a] | PRJ-DV-003", text)
            self.assertNotIn("| assets |", text)
            self.assertEqual(text.count("- [s] Suspended (standby)"), 1)

    def test_keeps_active_statuses_derived_from_tasks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            cases = [
                ("PRJ-DV-001", ("[ ]",), "[ ]"),
                ("PRJ-DV-002", ("[x]", "[ ]"), "[~]"),
                ("PRJ-DV-003", ("[x]", "[>]", "[-]"), "[x]"),
                ("PRJ-DV-004", ("[x]", "[!]"), "[~]"),
                ("PRJ-DV-005", (), "[ ]"),
                ("PRJ-DV-006", ("[~]",), "[~]"),
            ]
            for code, statuses, _ in cases:
                self.create_story(docs, code, *statuses)
            self.create_story(docs / "_archive/stories", "PRJ-DV-007", "[x]")

            result = self.run_script(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            text = (docs / "planning.md").read_text(encoding="utf-8")
            for code, _, expected in cases:
                with self.subTest(story=code):
                    self.assertIn(f"| {expected} | {code} |", text)
            self.assertIn("| [a] | PRJ-DV-007 |", text)

    def test_duplicate_active_and_archived_story_leaves_planning_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            self.create_story(docs, "PRJ-DV-001", "[x]")
            self.create_story(docs / "_archive/stories", "PRJ-DV-001", "[x]")
            planning = docs / "planning.md"
            original = HEADER + "| [x] | PRJ-DV-001 | Manuale | - |\n"
            planning.write_text(original, encoding="utf-8")

            result = self.run_script(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("PRJ-DV-001", result.stderr)
            self.assertEqual(planning.read_text(encoding="utf-8"), original)

    def test_adds_archive_marker_to_list_before_explanatory_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            self.create_story(docs, "PRJ-DV-001", "[x]")
            planning = docs / "planning.md"
            note = "Questi stati descrivono il ciclo di vita della storia.\n\n"
            header = HEADER.replace(
                "- [x] Completato\n\n", "- [x] Completato\n\n" + note
            )
            planning.write_text(header, encoding="utf-8")

            for _ in range(2):
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = planning.read_text(encoding="utf-8")
                self.assertIn(
                    "- [x] Completato\n- [a] Archived\n- [e] Evergreen (always open)\n- [r] Reopened\n- [s] Suspended (standby)\n\n" + note,
                    text,
                )
                self.assertEqual(text.count("- [a] Archived"), 1)

    def test_preserves_and_reports_rows_without_active_or_archived_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            self.create_story(docs, "PRJ-DV-001", "[x]")
            planning = docs / "planning.md"
            missing_rows = (
                "|  [x]  | PRJ-DV-002 | Storia senza cartella con \\| pipe | PRJ-DV-001 |\n"
                "| [a] | PRJ-DV-003 | Archivio non disponibile | PRJ-DV-002 |\n"
                "| [e] | PRJ-DV-004 | Evergreen senza cartella | - |\n"
                "| [s] | PRJ-DV-005 | Sospesa senza cartella | PRJ-DV-002 |\n"
            )
            planning.write_text(
                HEADER
                + "| [~] | PRJ-DV-001 | Descrizione manuale | - |\n"
                + missing_rows,
                encoding="utf-8",
            )

            for _ in range(2):
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = planning.read_text(encoding="utf-8")
                self.assertIn(missing_rows, text)
                self.assertIn("| [x] | PRJ-DV-001 | Descrizione manuale | - |", text)
                self.assertIn("PRJ-DV-002", result.stderr)
                self.assertIn("PRJ-DV-003", result.stderr)
                self.assertIn("PRJ-DV-004", result.stderr)
                self.assertIn("PRJ-DV-005", result.stderr)
                self.assertIn("preserved", result.stderr)

    def test_preserves_footer_and_does_not_import_rows_from_later_tables(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            self.create_story(docs, "PRJ-DV-001", "[x]")
            planning = docs / "planning.md"
            footer = (
                "\n## Note manuali\n\n"
                "Conservare questo testo e il link [analisi](notes.md).\n\n"
                "| Status | Story | Short Description | Depends On |\n"
                "| --- | --- | --- | --- |\n"
                "| [ ] | PRJ-DV-099 | Esempio estraneo al planning | - |\n"
                "\nUltima nota senza newline"
            )
            planning.write_text(
                HEADER + "| [ ] | PRJ-DV-001 | Manuale | - |\n" + footer,
                encoding="utf-8",
            )

            for _ in range(2):
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = planning.read_text(encoding="utf-8")
                self.assertTrue(text.endswith(footer))
                self.assertEqual(text.count("PRJ-DV-099"), 1)
                self.assertNotIn("PRJ-DV-099", result.stderr)
                self.assertIn("| [x] | PRJ-DV-001 | Manuale | - |", text)

    def test_empty_table_with_footer_is_unchanged_across_repeated_syncs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            docs.mkdir(parents=True)
            planning = docs / "planning.md"
            original = HEADER.replace(
                "- [x] Completato\n",
                "- [x] Completato\n- [a] Archiviato\n- [e] Evergreen (sempre aperta)\n- [r] Riaperta\n- [s] Sospesa (standby)\n",
            ) + "\n## Note\n\nNessuna storia registrata.\n"
            planning.write_text(original, encoding="utf-8")

            for _ in range(2):
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(planning.read_text(encoding="utf-8"), original)

    def test_evergreen_overrides_task_completion_until_explicitly_removed(self) -> None:
        for statuses in ((), ("[x]", "[>]", "[-]"), ("[ ]", "[~]")):
            with self.subTest(statuses=statuses), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                docs = root / "_docs/PRJ-DV"
                story = self.create_story(docs, "PRJ-DV-001", *statuses)
                tasklist = (story / "02_tasklist.md").read_bytes()
                planning = docs / "planning.md"
                row = "| [e] | PRJ-DV-001 | Manutenzione continua | PRJ-DV-009 |\n"
                footer = "\n## Note\n\nQuesta storia resta aperta."
                planning.write_text(HEADER + row + footer, encoding="utf-8")

                for _ in range(2):
                    result = self.run_script(root)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    text = planning.read_text(encoding="utf-8")
                    self.assertIn(row, text)
                    self.assertEqual(text.count("- [e] Evergreen"), 1)
                    self.assertTrue(text.endswith(footer))
                    self.assertEqual((story / "02_tasklist.md").read_bytes(), tasklist)

                planning.write_text(text.replace("| [e] | PRJ-DV-001", "| [ ] | PRJ-DV-001"), encoding="utf-8")
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = "[ ]" if not statuses else "[x]" if "[x]" in statuses else "[~]"
                self.assertIn(f"| {expected} | PRJ-DV-001 |", planning.read_text(encoding="utf-8"))

    def test_evergreen_in_archive_is_reported_without_overwriting_planning(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            self.create_story(docs / "_archive/stories", "PRJ-DV-001", "[x]")
            planning = docs / "planning.md"
            original = HEADER + "| [e] | PRJ-DV-001 | Evergreen | - |\n"
            planning.write_text(original, encoding="utf-8")

            result = self.run_script(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("evergreen story is in archive", result.stderr)
            self.assertEqual(planning.read_text(encoding="utf-8"), original)

    def test_reopened_story_stays_open_until_delivery_explicitly_starts_work(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            story = self.create_story(docs, "PRJ-DV-001", "[x]", "[x]")
            tasklist_path = story / "02_tasklist.md"
            tasklist = tasklist_path.read_text(encoding="utf-8")
            planning = docs / "planning.md"
            row = "| [r] | PRJ-DV-001 | Ripresa della storia | PRJ-DV-009 |\n"
            planning.write_text(HEADER + row, encoding="utf-8")

            for _ in range(2):
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = planning.read_text(encoding="utf-8")
                self.assertIn(row, text)
                self.assertEqual(text.count("- [r] Reopened"), 1)
                self.assertEqual(tasklist_path.read_text(encoding="utf-8"), tasklist)

            tasklist_path.write_text(tasklist.replace("[x] | F01T01", "[~] | F01T01"), encoding="utf-8")
            planning.write_text(text.replace("| [r] | PRJ-DV-001", "| [~] | PRJ-DV-001"), encoding="utf-8")
            result = self.run_script(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("| [~] | PRJ-DV-001 |", planning.read_text(encoding="utf-8"))

            tasklist_path.write_text(tasklist, encoding="utf-8")
            result = self.run_script(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("| [x] | PRJ-DV-001 |", planning.read_text(encoding="utf-8"))

    def test_reopened_story_in_archive_does_not_overwrite_planning(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            self.create_story(docs / "_archive/stories", "PRJ-DV-001", "[x]")
            planning = docs / "planning.md"
            original = HEADER + "| [r] | PRJ-DV-001 | Riapertura incompleta | - |\n"
            planning.write_text(original, encoding="utf-8")

            result = self.run_script(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("reopened story is in archive", result.stderr)
            self.assertEqual(planning.read_text(encoding="utf-8"), original)

    def test_suspended_story_preserves_pause_and_tasks_until_explicit_resume(self) -> None:
        cases = (
            (None, "[ ]"),
            ((), "[ ]"),
            (("[x]", "[~]", "[ ]"), "[~]"),
            (("[x]", "[>]", "[-]"), "[x]"),
            (("[x]", "[!]"), "[~]"),
        )
        for statuses, resumed_status in cases:
            with self.subTest(statuses=statuses), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                docs = root / "_docs/PRJ-DV"
                story = self.create_story(docs, "PRJ-DV-001", *(statuses or ()))
                tasklist_path = story / "02_tasklist.md"
                if statuses is None:
                    tasklist_path.unlink()
                tasklist = tasklist_path.read_bytes() if tasklist_path.exists() else None
                planning = docs / "planning.md"
                row = "|  [s]  | PRJ-DV-001 | Sviluppo sospeso | PRJ-DV-009 |\n"
                footer = "\n## Note\n\nIn attesa di ripresa."
                planning.write_text(HEADER + row + footer, encoding="utf-8")

                for _ in range(2):
                    result = self.run_script(root)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    text = planning.read_text(encoding="utf-8")
                    self.assertIn(row, text)
                    self.assertEqual(text.count("- [s] Suspended (standby)"), 1)
                    self.assertTrue(text.endswith(footer))
                    self.assertTrue(story.is_dir())
                    if tasklist is None:
                        self.assertFalse(tasklist_path.exists())
                    else:
                        self.assertEqual(tasklist_path.read_bytes(), tasklist)

                planning.write_text(text.replace("|  [s]  |", "|  [~]  |"), encoding="utf-8")
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(
                    row.replace("[s]", resumed_status), planning.read_text(encoding="utf-8")
                )

    def test_suspended_story_in_archive_does_not_overwrite_planning(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            self.create_story(docs / "_archive/stories", "PRJ-DV-001", "[x]")
            planning = docs / "planning.md"
            original = HEADER + "| [s] | PRJ-DV-001 | Sospesa | - |\n"
            planning.write_text(original, encoding="utf-8")

            result = self.run_script(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("suspended story is in archive", result.stderr)
            self.assertEqual(planning.read_text(encoding="utf-8"), original)

    def test_existing_standby_legend_in_middle_of_list_is_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            self.create_story(docs, "PRJ-DV-001", "[~]")
            planning = docs / "planning.md"
            header = HEADER.replace(
                "- [~] In corso\n", "- [~] In corso\n- [s] In pausa su richiesta\n"
            )
            planning.write_text(
                header + "| [s] | PRJ-DV-001 | Sospesa | - |\n", encoding="utf-8"
            )

            for _ in range(2):
                result = self.run_script(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = planning.read_text(encoding="utf-8")
                self.assertEqual(text.count("- [s]"), 1)
                self.assertIn("- [s] In pausa su richiesta\n", text)
                self.assertEqual(text.count("- [r] Reopened"), 1)

    def test_unrecognized_or_ambiguous_table_is_not_overwritten(self) -> None:
        originals = (
            "# Planning\n\nSolo note manuali, senza tabella.\n",
            V1 + "# Planning\n\nSolo note manuali, senza tabella.\n",
            HEADER.replace(V1, ""),
            HEADER.replace("| --- | --- | --- | --- |", "Separatore mancante"),
            HEADER + "| [?] | PRJ-DV-001 | Stato personalizzato | - |\n",
            HEADER + "| [x] | PRJ-DV-001 | Duplicata | - |\n" * 2,
        )
        for original in originals:
            with self.subTest(planning=original), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                docs = root / "_docs/PRJ-DV"
                self.create_story(docs, "PRJ-DV-001", "[x]")
                planning = docs / "planning.md"
                planning.write_text(original, encoding="utf-8")

                result = self.run_script(root)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("planning left unchanged", result.stderr)
                self.assertEqual(planning.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
