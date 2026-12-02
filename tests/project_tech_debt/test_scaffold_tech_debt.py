from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (
    Path(__file__).parents[2]
    / "skills/project-tech-debt/scripts/scaffold_tech_debt.py"
)

V1 = "<!--\nlanguage: it\ndocument-schema: jumpyspec.document/v1\n-->\n"
REGISTER_TABLE = (
    "<!-- jumpyspec:table debt.register state,id,area,description,severity,story,detail -->\n"
    "| Status | ID | Area | Descrizione sintetica | Severita | Storia collegata | Dettaglio |\n"
    "| --- | --- | --- | --- | --- | --- | --- |\n"
)


class ScaffoldTechDebtTest(unittest.TestCase):
    def run_script(self, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "PRJ-DV", "--project-root", str(root), "--language", "it", *args],
            check=False,
            capture_output=True,
            text=True,
        )

    def add_debt(self, root: Path) -> subprocess.CompletedProcess[str]:
        return self.run_script(root, "--add", "--area", "src/module.py", "--description", "Nuovo TD")

    def test_reserves_ids_present_only_in_register_for_every_status(self) -> None:
        for status in ("[ ]", "[~]", "[x]", "[a]", "[e]"):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                debts = root / "_docs/PRJ-DV/_tech_debt"
                debts.mkdir(parents=True)
                original = (
                    V1 + "# Registro esistente\n\n"
                    + REGISTER_TABLE
                    + f"| {status} | TD-0042 | API | Collegato a TD-0999 | Media | - | - |\n"
                )
                register = debts / "00_tech_debt.md"
                register.write_text(original, encoding="utf-8")

                result = self.add_debt(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((debts / "TD-0043.md").exists())
                self.assertFalse((debts / "TD-0042.md").exists())
                self.assertTrue(register.read_text(encoding="utf-8").startswith(original))

    def test_uses_highest_id_across_active_files_register_and_archive(self) -> None:
        for active, registered, archived in ((12, 7, 4), (2, 12, 4), (2, 7, 12)):
            with self.subTest(ids=(active, registered, archived)), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                docs = root / "_docs/PRJ-DV"
                debts = docs / "_tech_debt"
                archive = docs / "_archive/tech_debt"
                debts.mkdir(parents=True)
                archive.mkdir(parents=True)
                (debts / f"TD-{active:04d}.md").write_bytes(b"Dettaglio attivo.\n")
                archived_detail = archive / f"TD-{archived:04d}.md"
                archived_detail.write_bytes(b"Dettaglio risolto archiviato.\n")
                original = V1 + REGISTER_TABLE + f"| [x] | TD-{registered:04d} | API | Solo registro | Media | - | - |\n"
                register = debts / "00_tech_debt.md"
                register.write_text(original, encoding="utf-8")

                result = self.add_debt(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((debts / "TD-0013.md").exists())
                self.assertEqual(archived_detail.read_bytes(), b"Dettaglio risolto archiviato.\n")
                self.assertEqual((debts / f"TD-{active:04d}.md").read_bytes(), b"Dettaglio attivo.\n")
                self.assertTrue(register.read_text(encoding="utf-8").startswith(original))

    def test_archive_only_reserves_id_even_when_register_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            archive = docs / "_archive/tech_debt"
            archive.mkdir(parents=True)
            (archive / "TD-0042.md").write_bytes(b"Dettaglio storico.\n")

            result = self.add_debt(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((docs / "_tech_debt/TD-0043.md").exists())
            self.assertFalse((docs / "_tech_debt/TD-0042.md").exists())

    def test_add_after_archiving_preserves_row_links_and_detail(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            docs.mkdir(parents=True)
            first = self.add_debt(root)
            self.assertEqual(first.returncode, 0, first.stderr)
            debts = docs / "_tech_debt"
            register = debts / "00_tech_debt.md"
            archive = docs / "_archive/tech_debt"
            archive.mkdir(parents=True)
            detail = (debts / "TD-0001.md").rename(archive / "TD-0001.md")
            archived_content = detail.read_text(encoding="utf-8").replace(
                "[ ] Da fare", "[x] Risolto"
            ).replace("(00_tech_debt.md)", "(../../_tech_debt/00_tech_debt.md)")
            detail.write_text(archived_content, encoding="utf-8")
            original = register.read_text(encoding="utf-8").replace(
                "| [ ] | TD-0001 |", "| [a] | TD-0001 |"
            ).replace("[TD-0001](TD-0001.md)", "[TD-0001](../_archive/tech_debt/TD-0001.md)")
            register.write_text(original, encoding="utf-8")

            result = self.add_debt(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((debts / "TD-0002.md").exists())
            self.assertFalse((debts / "TD-0001.md").exists())
            self.assertTrue(register.read_text(encoding="utf-8").startswith(original))
            self.assertEqual(detail.read_text(encoding="utf-8"), archived_content)
            self.assertEqual((debts / "../_archive/tech_debt/TD-0001.md").resolve(), detail.resolve())
            self.assertEqual((archive / "../../_tech_debt/00_tech_debt.md").resolve(), register.resolve())

    def test_inserts_new_rows_before_footer_preserving_notes_and_archived_rows(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            debts = root / "_docs/PRJ-DV/_tech_debt"
            debts.mkdir(parents=True)
            register = debts / "00_tech_debt.md"
            prefix = (
                V1 + "# Registro\n\nNota introduttiva da preservare.\n\n"
                + REGISTER_TABLE
                + "| [a] | TD-0004 | API | Archiviato con \\| pipe | Media | - | [TD-0004](../_archive/tech_debt/TD-0004.md) |\n"
            )
            footer = (
                "\n## Note manuali\n\nTesto con [link](notes.md).\n\n"
                "| Tipo | Nota |\n| --- | --- |\n| Import | Storico |\n\n"
                "Ultima nota senza newline"
            )
            register.write_text(prefix + footer, encoding="utf-8")

            for code in ("TD-0005", "TD-0006"):
                result = self.add_debt(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = register.read_text(encoding="utf-8")
                self.assertTrue(text.startswith(prefix))
                self.assertTrue(text.endswith(footer))
                self.assertLess(text.index(f"| [ ] | {code} |"), text.index("## Note manuali"))
                self.assertTrue((debts / f"{code}.md").exists())

    def test_inserts_first_row_in_empty_table_with_or_without_footer(self) -> None:
        for footer in ("", "\n## Note\n\nRegistro inizialmente vuoto."):
            with self.subTest(footer=footer), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                debts = root / "_docs/PRJ-DV/_tech_debt"
                debts.mkdir(parents=True)
                register = debts / "00_tech_debt.md"
                register.write_text(V1 + REGISTER_TABLE.rstrip("\n") + "\n" + footer, encoding="utf-8")

                result = self.add_debt(root)
                self.assertEqual(result.returncode, 0, result.stderr)
                text = register.read_text(encoding="utf-8")
                self.assertTrue(text.startswith(V1 + REGISTER_TABLE + "| [ ] | TD-0001 |"))
                if footer:
                    self.assertTrue(text.endswith(footer))
                self.assertTrue((debts / "TD-0001.md").exists())

    def test_invalid_register_does_not_create_detail_or_change_existing_content(self) -> None:
        originals = (
            "# Registro\n\nSolo note, senza tabella.\n",
            V1 + "# Registro\n\nSolo note, senza tabella.\n",
            V1 + REGISTER_TABLE.replace("| --- | --- | --- | --- | --- | --- | --- |", "Separatore mancante"),
        )
        for original in originals:
            with self.subTest(register=original), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                debts = root / "_docs/PRJ-DV/_tech_debt"
                debts.mkdir(parents=True)
                register = debts / "00_tech_debt.md"
                register.write_text(original, encoding="utf-8")

                result = self.add_debt(root)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("register left unchanged", result.stderr)
                self.assertEqual(register.read_text(encoding="utf-8"), original)
                self.assertEqual({path.name for path in debts.iterdir()}, {"00_tech_debt.md"})

    def test_creates_evergreen_debt_and_preserves_it_when_adding_regular_debt(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            docs.mkdir(parents=True)
            result = self.run_script(
                root, "--add", "--evergreen", "--area", "API", "--description", "Manutenzione continua"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            debts = docs / "_tech_debt"
            detail = debts / "TD-0001.md"
            evergreen_content = detail.read_text(encoding="utf-8")
            self.assertIn("- **Status**: [e] Evergreen", evergreen_content)
            register = debts / "00_tech_debt.md"
            evergreen_register = register.read_text(encoding="utf-8")
            self.assertIn("| [e] | TD-0001 |", evergreen_register)
            self.assertIn("- [e] Evergreen (always open)", evergreen_register)

            result = self.add_debt(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(detail.read_text(encoding="utf-8"), evergreen_content)
            text = register.read_text(encoding="utf-8")
            self.assertTrue(text.startswith(evergreen_register))
            self.assertIn("| [ ] | TD-0002 |", text)

    def test_evergreen_adds_missing_legend_before_notes_without_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            debts = root / "_docs/PRJ-DV/_tech_debt"
            debts.mkdir(parents=True)
            register = debts / "00_tech_debt.md"
            note = "\nQuesti stati descrivono il ciclo del debito.\n\n"
            prefix = (
                V1 + "# Registro\n\n<!-- jumpyspec:section document.status_convention -->\n## Convenzione stato\n\n"
                "- [ ] Da fare\n- [~] In corso\n- [x] Risolto\n"
            )
            footer = "\n## Note\n\nConservare le note finali."
            register.write_text(prefix + note + REGISTER_TABLE + footer, encoding="utf-8")

            for code in ("TD-0001", "TD-0002"):
                result = self.run_script(
                    root, "--add", "--evergreen", "--area", "API", "--description", "Continuativo"
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                text = register.read_text(encoding="utf-8")
                self.assertIn("- [x] Risolto\n- [e] Evergreen (always open)\n" + note, text)
                self.assertEqual(text.count("- [e] Evergreen"), 1)
                self.assertIn(f"| [e] | {code} |", text)
                self.assertTrue(text.endswith(footer))

    def test_nested_docs_root_registers_debt_in_the_project_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs_root = root / "_docs/AREA"
            (docs_root / "PRJ-DV").mkdir(parents=True)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "PRJ-DV", "--docs-root", str(docs_root), "--language", "it",
                 "--add", "--area", "API", "--description", "Annidato"],
                check=False, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            debts = docs_root / "PRJ-DV/_tech_debt"
            self.assertIn("| [ ] | TD-0001 |", (debts / "00_tech_debt.md").read_text(encoding="utf-8"))
            self.assertTrue((debts / "TD-0001.md").exists())
            self.assertFalse((root / "_docs/PRJ-DV").exists())

    def test_evergreen_flag_requires_add_without_creating_register(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = root / "_docs/PRJ-DV"
            docs.mkdir(parents=True)
            result = self.run_script(root, "--evergreen")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--evergreen requires --add", result.stderr)
            self.assertFalse((docs / "_tech_debt").exists())


if __name__ == "__main__":
    unittest.main()
