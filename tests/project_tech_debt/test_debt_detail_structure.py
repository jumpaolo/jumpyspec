"""Debt details mark the area field and the standard sections, read by key whatever the labels."""
from __future__ import annotations

from io import StringIO
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).parents[2] / "skills" / "project-tech-debt"
SCRIPT = SKILL / "scripts" / "scaffold_tech_debt.py"
MIGRATION = SKILL / "scripts" / "preview_debt_options_migration.py"
sys.path.insert(0, str(SKILL / "scripts"))

import document_contract  # noqa: E402
import preview_debt_options_migration  # noqa: E402

SECTIONS = ("document.context", "debt.impact", "debt.options", "debt.recommendation", "debt.notes")
OPTIONS_MARKER = "<!-- jumpyspec:table debt.options option,pattern,pros,cons -->\n"
EXAMPLES = SKILL / "references/examples"


def example(language: str = "en") -> str:
    return (EXAMPLES / language / "TD-0001.md").read_text(encoding="utf-8")


class DebtDetailStructureTest(unittest.TestCase):
    def add_debt(self, language: str) -> str:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / "_docs/APP-DEMO").mkdir(parents=True)
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "APP-DEMO", "--project-root", str(root),
                                 "--language", language, "--author", "Tester", "--add", "--area", "src/search.py",
                                 "--description", "Missing search index", "--title", "Missing search index"],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return (root / "_docs/APP-DEMO/_tech_debt/TD-0001.md").read_text(encoding="utf-8")

    def test_scaffold_marks_the_area_field_and_the_standard_sections(self) -> None:
        for language in ("it", "en"):
            with self.subTest(language=language):
                text = self.add_debt(language)
                self.assertIn("<!-- jumpyspec:field debt.area -->\n- **Area**: `src/search.py`\n", text)
                for key in SECTIONS:
                    self.assertIsNotNone(document_contract.section(text, key), key)
                body = document_contract.section(text, "debt.options").group("body")
                self.assertIn(OPTIONS_MARKER + "| # | Pattern | Pros | Cons |\n", body)
                self.assertEqual(document_contract.debt_options(text), ([], []))

    def test_reads_examples_using_column_ids_in_both_languages(self) -> None:
        for language in ("en", "it"):
            with self.subTest(language=language):
                rows, warnings = document_contract.debt_options(example(language))
                self.assertEqual(warnings, [])
                self.assertEqual([row["option"] for row in rows], ["1", "2"])
                self.assertEqual(list(rows[0]), ["option", "pattern", "pros", "cons"])

    def test_reads_aligned_tables_with_escaped_pipes_and_nonconsecutive_ids(self) -> None:
        text = example().replace("| # | Pattern | Pros | Cons |", "| Pros | Cons | Pattern | # |")
        text = text.replace("| --- | --- | --- | --- |", "| :--- | --- | :---: | ---: |")
        text = text.replace("| 2 | Cache frequent searches", "| 3 | Cache \\| memoize frequent searches")
        rows, warnings = document_contract.debt_options(text)
        self.assertEqual(warnings, [])
        self.assertEqual(rows[1],
                         {"option": "3", "pattern": r"Cache \| memoize frequent searches",
                          "pros": "Fewer repeated queries", "cons": "Requires cache invalidation"})

    def test_rejects_malformed_marked_options_tables(self) -> None:
        cases = (
            ("option,pattern,pros,cons", "option,pros,pattern,cons", "Invalid semantic identifier or columns"),
            ("| # | Pattern | Pros | Cons |", "| # | Pattern | Pros |", "Invalid table header"),
            ("| --- | --- | --- | --- |", "| --- | --- | --- |", "Invalid table separator"),
            ("| Faster lookups | Extra disk space |", "| Extra disk space |", "expected 4 cells"),
            ("| 1 | Add an index", "1 | Add an index", "expected 4 cells"),
            (OPTIONS_MARKER, OPTIONS_MARKER * 2, "Duplicate semantic identifier"),
            ("jumpyspec:section debt.options", "jumpyspec:section debt.impact", "must be inside"),
        )
        for old, new, error in cases:
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, error):
                document_contract.debt_options(example().replace(old, new))

    def test_warns_about_invalid_option_ids_and_retains_valid_rows(self) -> None:
        for value, expected in (("", ["1", "3"]), ("abc", ["1", "3"]), ("02", ["1", "3"]),
                                ("0", ["1", "3"]), ("-1", ["1", "3"]), ("1", ["3"])):
            with self.subTest(value=value):
                text = example().replace("| 2 | Cache", f"| {value} | Cache")
                text = text.replace("\n\nConfirm", "\n| 3 | Tune queries | Less work | Slower reports |\n\nConfirm")
                rows, warnings = document_contract.debt_options(text)
                self.assertEqual([row["option"] for row in rows], expected)
                if value == "1":
                    self.assertEqual(len(warnings), 2)
                    for warning in warnings:
                        self.assertIn("Duplicate option ID '1' in debt.options at line ", warning)
                else:
                    self.assertEqual(len(warnings), 1)
                    self.assertIn(f"Invalid option ID {value!r} in debt.options at line ", warnings[0])

    def test_reads_table_with_prose_on_both_sides(self) -> None:
        text = example("it")
        body = document_contract.section(text, "debt.options").group("body")
        before, table_and_after = body.split(OPTIONS_MARKER)
        self.assertIn("Entrambi gli approcci si possono completare", before)
        self.assertIn("Verificare lo spazio disponibile su disco", table_and_after)
        rows, warnings = document_contract.debt_options(text)
        self.assertEqual([row["option"] for row in rows], ["1", "2"])
        self.assertEqual(warnings, [])

    def test_unmarked_options_are_valid_section_content(self) -> None:
        text = example().replace(OPTIONS_MARKER, "").replace("| 2 | Cache", "| 1 | Cache")
        sample = "```markdown\n" + OPTIONS_MARKER + "| Example |\n```\n\n"
        text = text.replace("## Remediation options\n\n", "## Remediation options\n\n" + sample)
        document_contract.require_schema(text)
        self.assertIn("| 1 | Cache", document_contract.section(text, "debt.options").group("body"))
        self.assertEqual(document_contract.debt_options(text), ([], []))

    def test_sections_are_read_by_key_whatever_the_labels(self) -> None:
        text = ("<!--\ndocument-schema: jumpyspec.document/v1\n-->\n# TD-0001 - Fehlender Index\n\n"
                "<!-- jumpyspec:section debt.recommendation -->\n## Empfohlene Lösung\n\nIndex anlegen.\n\n"
                "## Abschluss\n\nFrei.\n")
        body = document_contract.section(text, "debt.recommendation").group("body")
        self.assertIn("Index anlegen.", body)
        self.assertNotIn("Frei.", body)
        self.assertIsNone(document_contract.section(text, "debt.impact"))


class DebtOptionsMigrationTest(unittest.TestCase):
    def test_preview_accepts_an_alias_for_the_working_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            docs = root / "_docs/APP-DEMO"
            active = docs / "_tech_debt"
            active.mkdir(parents=True)
            (active / "TD-0001.md").write_bytes(example().encode())
            alias = root / "_docs" / ".."
            with (
                patch.object(Path, "cwd", return_value=alias),
                patch.object(sys, "argv", [str(MIGRATION), str(docs)]),
                patch.object(sys, "stderr", new_callable=StringIO) as diagnostics,
            ):
                self.assertEqual(preview_debt_options_migration.main(), 0)
            self.assertIn("0 proposed, 1 already marked, 0 skipped", diagnostics.getvalue())

    def test_preview_active_and_archived_details_and_applies_only_the_reviewed_marker_lines(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            docs = Path("_docs/Product team/APP-DEMO")
            active = root / docs / "_tech_debt"
            archived = root / docs / "_archive/tech_debt"
            active.mkdir(parents=True)
            archived.mkdir(parents=True)
            active_detail = active / "TD-0001.md"
            archived_detail = archived / "TD-0002.md"
            invalid = active / "TD-0003.md"
            marked = active / "TD-0004.md"
            duplicate = archived / "TD-0005.md"

            commented_table = "<!--\n| Example | A | B | C |\n| --- | --- | --- | --- |\n-->\n\n"
            active_example = example("it").replace(OPTIONS_MARKER, commented_table + OPTIONS_MARKER)
            # A header-only table ending at EOF exercises the patch's missing-newline handling.
            archived_example = example().split("\n| 1 |", 1)[0]
            expected = {
                active_detail: active_example.rstrip().replace("\n", "\r\n").encode(),
                archived_detail: archived_example.encode(),
            }
            before = {}
            for path, content in expected.items():
                marker = OPTIONS_MARKER.encode()
                if b"\r\n" in content:
                    marker = marker.replace(b"\n", b"\r\n")
                before[path] = content.replace(marker, b"", 1)
            before[marked] = example().encode()
            before[invalid] = example().replace(OPTIONS_MARKER, "").replace("| Faster lookups |", "").encode()
            before[duplicate] = example().replace(OPTIONS_MARKER, "").replace("| 2 | Cache", "| 1 | Cache").encode()
            for path, content in before.items():
                path.write_bytes(content)

            command = [sys.executable, "-B", str(MIGRATION), str(docs)]
            preview = subprocess.run(command, cwd=root, capture_output=True)
            self.assertEqual(preview.returncode, 1, preview.stderr)
            self.assertIn(b"TD-0003.md: Invalid row in debt.options", preview.stderr)
            self.assertIn(b"TD-0005.md: Duplicate option ID '1'", preview.stderr)
            self.assertIn(b"2 proposed, 1 already marked, 2 skipped", preview.stderr)
            changes = [line for line in preview.stdout.splitlines()
                       if line.startswith((b"+", b"-")) and not line.startswith((b"+++", b"---"))]
            self.assertEqual(changes, [b"+" + OPTIONS_MARKER.strip().encode()] * 2)
            self.assertEqual({path: path.read_bytes() for path in before}, before)

            git = shutil.which("git")
            if git is None:
                self.skipTest("git is required to verify patch application")
            patch_file = root / "td-options.patch"
            patch_file.write_bytes(preview.stdout)
            git_config = root / "gitconfig"
            git_config.write_text("[core]\n\tautocrlf = true\n", encoding="utf-8", newline="\n")
            git_env = {**os.environ, "GIT_CONFIG_GLOBAL": str(git_config)}
            apply_patch = [git, "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn"]
            for args in (["--check"], []):
                applied = subprocess.run([*apply_patch, *args, str(patch_file)], cwd=root,
                                         env=git_env, capture_output=True)
                self.assertEqual(applied.returncode, 0, applied.stderr)
            for path, content in (before | expected).items():
                self.assertEqual(path.read_bytes(), content, str(path.relative_to(root)))
            repeated = subprocess.run(command, cwd=root, capture_output=True)
            self.assertEqual(repeated.stdout, b"")
            self.assertIn(b"0 proposed, 3 already marked, 2 skipped", repeated.stderr)


if __name__ == "__main__":
    unittest.main()
