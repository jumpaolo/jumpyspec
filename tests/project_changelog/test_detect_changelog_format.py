from __future__ import annotations

import importlib.util
import tempfile
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).parents[2]
SCRIPT = PROJECT_ROOT / "skills/project-changelog/scripts/detect_changelog_format.py"


def load_detector():
    spec = importlib.util.spec_from_file_location("detect_changelog_format", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Impossibile caricare {SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DetectChangelogFormatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.detector = load_detector()

    def analyze(self, content: str) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as directory:
            changelog = Path(directory) / "CHANGELOG.md"
            changelog.write_text(content, encoding="utf-8")
            return self.detector.analyze(changelog)

    def test_detects_keep_a_changelog_conventions(self) -> None:
        report = self.analyze(
            """# Changelog

## [Unreleased]

### Added
- New export support for operators.

## [1.1.0] - 2026-08-20
### Fixed
- Fixed retry behavior.

## [1.0.0] - 2026-08-01

[Unreleased]: https://example.test/compare/v1.1.0...HEAD
[1.1.0]: https://example.test/compare/v1.0.0...v1.1.0
"""
        )

        self.assertEqual(report["status"], "detected")
        self.assertEqual(report["heading_style"], "atx-bracketed-version-date")
        self.assertEqual(report["unreleased"], {"present": True, "label": "[Unreleased]"})
        self.assertIs(report["grouped_categories"], True)
        self.assertEqual(report["entry_grouping"], "category-headings")
        self.assertEqual(report["entry_prefix_style"], "absent")
        self.assertEqual(report["language"], "en")
        self.assertEqual(report["release_order"], "newest-first")
        self.assertEqual(report["compare_links"], {"present": True, "style": "reference"})

    def test_detects_setext_inline_italian_format(self) -> None:
        report = self.analyze(
            """Prossima versione
=================

- `CORE-12`: add - Aggiunge il supporto per esportare i risultati.

Versione 2.0.0 - 2026-08-20
==============================

- `CORE-10`: fix - Corregge la gestione degli errori.

Versione 1.0.0 - 2026-07-01
==============================
"""
        )

        self.assertEqual(report["status"], "detected")
        self.assertEqual(report["heading_style"], "setext")
        self.assertEqual(report["unreleased"]["label"], "Prossima versione")
        self.assertIs(report["grouped_categories"], False)
        self.assertEqual(report["entry_grouping"], "inline-verb")
        self.assertEqual(report["entry_prefix_style"], "backtick-colon")
        self.assertEqual(report["language"], "it")

    def test_reports_mixed_entry_prefixes_as_ambiguous(self) -> None:
        report = self.analyze(
            """## Next
- `ABC-1`: add - Adds export support.
- Fixes retry behavior.

## 1.0.0 - 2026-08-01
"""
        )

        self.assertEqual(report["status"], "ambiguous")
        self.assertEqual(report["entry_prefix_style"], "mixed")
        self.assertTrue(any("mixed entry prefix" in issue for issue in report["issues"]))

    def test_reports_missing_and_empty_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = self.detector.analyze(Path(directory) / "CHANGELOG.md")
            empty_path = Path(directory) / "empty.md"
            empty_path.write_text("\n", encoding="utf-8")
            empty = self.detector.analyze(empty_path)

        self.assertEqual(missing["status"], "missing")
        self.assertEqual(empty["status"], "empty")

    def test_finds_a_case_variant_once(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            changelog = Path(directory) / "Changelog.md"
            changelog.write_text("## Next\n", encoding="utf-8")

            detected, issues = self.detector.find_changelog(Path(directory))

        self.assertEqual(detected, changelog.resolve())
        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()
