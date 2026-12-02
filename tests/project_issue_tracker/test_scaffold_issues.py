from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (
    Path(__file__).parents[2]
    / "skills"
    / "project-issue-tracker"
    / "scripts"
    / "scaffold_issues.py"
)


class ScaffoldIssuesTest(unittest.TestCase):
    def run_script(
        self,
        project_root: Path,
        *args: str,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "PRJ-DV",
                "--project-root",
                str(project_root),
                "--language", "it",
                *args,
            ],
            check=False,
            capture_output=True,
            text=True,
        )

    def create_project_docs(self, project_root: Path) -> Path:
        project_docs = project_root / "_docs" / "PRJ-DV"
        project_docs.mkdir(parents=True)
        return project_docs

    def test_initializes_register_without_creating_an_issue(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            project_docs = self.create_project_docs(project_root)

            result = self.run_script(project_root)
            issues_dir = project_docs / "_issues"

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                {path.name for path in issues_dir.iterdir()},
                {"00_issues.md"},
            )
            register = (issues_dir / "00_issues.md").read_text(encoding="utf-8")
            self.assertIn("# PRJ-DV - Issue register", register)
            self.assertIn("it does not automatically become technical debt", register)

    def test_adds_detail_and_register_row_without_overwriting_existing_issue(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            project_docs = self.create_project_docs(project_root)

            first = self.run_script(
                project_root,
                "--add",
                "--title",
                "Prima issue",
                "--area",
                "API | UI",
                "--origin",
                "Pilot",
                "--story",
                "PRJ-DV-001",
                "--task",
                "F01T02",
                "--td",
                "TD-0003",
            )
            issues_dir = project_docs / "_issues"
            first_detail = issues_dir / "ISS-0001.md"

            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertTrue(first_detail.exists())
            first_content = first_detail.read_text(encoding="utf-8")

            second = self.run_script(
                project_root,
                "--add",
                "--title",
                "Seconda issue",
                "--area",
                "Backend",
            )

            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(first_detail.read_text(encoding="utf-8"), first_content)
            self.assertTrue((issues_dir / "ISS-0002.md").exists())

            register = (issues_dir / "00_issues.md").read_text(encoding="utf-8")
            self.assertIn("[ISS-0001](ISS-0001.md)", register)
            self.assertIn("[ISS-0002](ISS-0002.md)", register)
            self.assertIn("API \\| UI", register)
            self.assertIn("[TD-0003](../_tech_debt/TD-0003.md)", register)

    def test_allocates_after_highest_id_found_only_in_register(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            project_docs = self.create_project_docs(project_root)
            init = self.run_script(project_root)
            self.assertEqual(init.returncode, 0, init.stderr)

            register_path = project_docs / "_issues" / "00_issues.md"
            register = register_path.read_text(encoding="utf-8")
            register_path.write_text(
                register + "| `[x]` | ISS-0042 | Storica | API | Bassa | Import | - | Risolta |\n",
                encoding="utf-8",
            )

            result = self.run_script(
                project_root,
                "--add",
                "--title",
                "Nuova issue",
                "--area",
                "API",
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((project_docs / "_issues" / "ISS-0043.md").exists())

    def test_archived_details_reserve_ids_even_without_a_register_row(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = self.create_project_docs(root)
            archive = docs / "_archive/issues"
            archive.mkdir(parents=True)
            archived = archive / "ISS-0042.md"
            archived.write_bytes(b"# ISS-0042\n\nEsito verificato da preservare.\n")
            before = (archived.read_bytes(), archived.stat().st_mtime_ns)
            # Other archives and filenames outside the namespace are irrelevant.
            other = docs / "_archive/tech_debt"
            other.mkdir()
            (other / "ISS-9999.md").write_text("Non e un archivio issue.\n", encoding="utf-8")
            (archive / "ISS-9999.md.bak").write_text("Backup fuori namespace.\n", encoding="utf-8")

            result = self.run_script(root, "--add", "--title", "Nuova", "--area", "API")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((docs / "_issues/ISS-0043.md").exists())
            self.assertFalse((docs / "_issues/ISS-0001.md").exists())
            self.assertEqual((archived.read_bytes(), archived.stat().st_mtime_ns), before)
            register = (docs / "_issues/00_issues.md").read_text(encoding="utf-8")
            self.assertNotIn("[ISS-0042]", register)
            self.assertIn("[ISS-0043](ISS-0043.md)", register)

    def test_next_id_uses_maximum_across_active_register_and_archive(self) -> None:
        for active_id, register_id, archive_id in ((30, 20, 10), (10, 30, 20), (10, 20, 30)):
            with self.subTest(active=active_id, register=register_id, archive=archive_id), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                docs = self.create_project_docs(root)
                self.assertEqual(self.run_script(root).returncode, 0)
                issues = docs / "_issues"
                active = issues / f"ISS-{active_id:04d}.md"
                active.write_text("Dettaglio attivo da preservare.\n", encoding="utf-8")
                archive = docs / "_archive/issues"
                archive.mkdir(parents=True)
                archived = archive / f"ISS-{archive_id:04d}.md"
                archived.write_text("Dettaglio archiviato da preservare.\n", encoding="utf-8")
                register = issues / "00_issues.md"
                historical_row = f"| `[a]` | [ISS-{register_id:04d}](../_archive/issues/ISS-{register_id:04d}.md) | Storica | API | Bassa | Import | - | Risolta |\n"
                register.write_text(register.read_text(encoding="utf-8") + historical_row, encoding="utf-8")
                before = {p: p.read_bytes() for p in (active, archived)}

                result = self.run_script(root, "--add", "--title", "Nuova", "--area", "API")

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((issues / "ISS-0031.md").exists())
                self.assertIn(historical_row, register.read_text(encoding="utf-8"))
                self.assertEqual({p: p.read_bytes() for p in before}, before)

    def test_nested_docs_root_keeps_archive_ids_local_to_the_project(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs_root = root / "_docs/AREA"
            archive = docs_root / "PRJ-DV/_archive/issues"
            archive.mkdir(parents=True)
            archived = archive / "ISS-0050.md"
            archived.write_bytes(b"Storico della issue scartata.\n")
            other = docs_root / "OTHER/_archive/issues"
            other.mkdir(parents=True)
            (other / "ISS-9999.md").write_text("Altro progetto.\n", encoding="utf-8")

            result = self.run_script(root, "--docs-root", str(docs_root), "--add", "--title", "Nuova", "--area", "API")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((docs_root / "PRJ-DV/_issues/ISS-0051.md").exists())
            self.assertFalse((root / "_docs/PRJ-DV").exists())
            self.assertEqual(archived.read_bytes(), b"Storico della issue scartata.\n")

    def test_exhausted_archived_namespace_does_not_reuse_ids_or_change_the_register(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            docs = self.create_project_docs(root)
            self.assertEqual(self.run_script(root).returncode, 0)
            archive = docs / "_archive/issues"
            archive.mkdir(parents=True)
            (archive / "ISS-9999.md").write_text("Ultimo identificativo riservato.\n", encoding="utf-8")
            before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in docs.rglob("*") if p.is_file()}

            result = self.run_script(root, "--add", "--title", "Nuova", "--area", "API")

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("namespace exhausted", result.stderr)
            after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in docs.rglob("*") if p.is_file()}
            self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
