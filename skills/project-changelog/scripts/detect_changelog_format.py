#!/usr/bin/env python3
"""Detect the conventions used by an existing changelog and print JSON."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Iterable, NamedTuple


CHANGELOG_NAMES = (
    "CHANGELOG.md",
    "Changelog.md",
    "changelog.md",
    "CHANGELOG",
    "CHANGES.md",
    "HISTORY.md",
)
UNRELEASED_WORDS = (
    "unreleased",
    "next",
    "non rilasciato",
    "non rilasciata",
    "prossima versione",
)
CATEGORY_WORDS = {
    "added",
    "changed",
    "deprecated",
    "removed",
    "fixed",
    "security",
    "aggiunto",
    "aggiunte",
    "aggiunti",
    "modificato",
    "modifiche",
    "deprecato",
    "rimosso",
    "rimosse",
    "corretto",
    "correzioni",
    "sicurezza",
}
ITALIAN_WORDS = {
    "aggiunge", "aggiunto", "corregge", "corretto", "della", "delle", "gestione",
    "migliora", "nuova", "nuovo", "per", "rilascio", "rimuove", "supporta",
}
ENGLISH_WORDS = {
    "added", "adds", "changed", "fixes", "fixed", "for", "improves", "new",
    "release", "removed", "removes", "support", "supports", "the",
}

ATX_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
SETEXT_RE = re.compile(r"^\s*(=+|-+)\s*$")
BULLET_RE = re.compile(r"^\s*[-*+]\s+(.+?)\s*$")
VERSION_RE = re.compile(r"(?<!\w)v?\d+\.\d+(?:\.\d+)?(?:[-+][0-9A-Za-z.-]+)?(?!\w)")
DATE_RE = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")
COMPARE_RE = re.compile(r"https?://\S*compare\S*", re.IGNORECASE)
REFERENCE_LINK_RE = re.compile(r"^\s*\[[^]]+\]:\s+https?://\S+", re.IGNORECASE)


class Heading(NamedTuple):
    line: int
    level: int
    text: str
    syntax: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Detect changelog conventions and print a JSON report."
    )
    parser.add_argument(
        "changelog",
        nargs="?",
        type=Path,
        help="Changelog path. If omitted, search common names in --project-root.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path.cwd(),
        help="Directory searched when no changelog path is supplied.",
    )
    return parser.parse_args()


def normalize_heading(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().strip("[]")).casefold()


def find_changelog(project_root: Path) -> tuple[Path | None, list[str]]:
    accepted_names = {name.casefold() for name in CHANGELOG_NAMES}
    if not project_root.is_dir():
        return None, [f"project root does not exist: {project_root}"]
    matches = sorted(
        (path.resolve() for path in project_root.iterdir() if path.is_file() and path.name.casefold() in accepted_names),
        key=lambda path: path.name.casefold(),
    )
    if len(matches) == 1:
        return matches[0], []
    if len(matches) > 1:
        return None, [f"multiple changelog candidates: {', '.join(str(p) for p in matches)}"]
    return None, []


def collect_headings(lines: list[str]) -> list[Heading]:
    headings: list[Heading] = []
    for index, line in enumerate(lines):
        atx = ATX_RE.match(line)
        if atx:
            headings.append(Heading(index + 1, len(atx.group(1)), atx.group(2).strip(), "atx"))
        if index and SETEXT_RE.match(line) and lines[index - 1].strip():
            underline = SETEXT_RE.match(line)
            assert underline is not None
            level = 1 if underline.group(1).startswith("=") else 2
            headings.append(Heading(index, level, lines[index - 1].strip(), "setext"))
    return headings


def is_unreleased(text: str) -> bool:
    normalized = normalize_heading(text)
    return any(word in normalized for word in UNRELEASED_WORDS)


def is_release_heading(text: str) -> bool:
    return bool(VERSION_RE.search(text)) or is_unreleased(text)


def release_heading_style(heading: Heading) -> str:
    if heading.syntax == "setext":
        return "setext"
    has_version = bool(VERSION_RE.search(heading.text))
    has_date = bool(DATE_RE.search(heading.text))
    bracketed = bool(re.search(r"\[[^]]*\d+\.\d+", heading.text))
    if has_version and has_date and bracketed:
        return "atx-bracketed-version-date"
    if has_version and has_date:
        return "atx-version-date"
    if has_version:
        return "atx-version"
    if is_unreleased(heading.text):
        return "atx-unreleased"
    return "atx-other"


def release_order(releases: list[Heading]) -> str:
    dated: list[date] = []
    for heading in releases:
        match = DATE_RE.search(heading.text)
        if not match:
            continue
        try:
            dated.append(date.fromisoformat(match.group(1)))
        except ValueError:
            return "inconsistent"
    if len(dated) < 2:
        return "unknown"
    if all(left >= right for left, right in zip(dated, dated[1:])):
        return "newest-first"
    if all(left <= right for left, right in zip(dated, dated[1:])):
        return "oldest-first"
    return "inconsistent"


def categories(
    headings: list[Heading], releases: list[Heading], lines: list[str]
) -> tuple[bool | None, list[str], bool]:
    if not releases:
        return None, [], False
    category_names: list[str] = []
    modes: set[bool] = set()
    ordered_releases = sorted(releases, key=lambda heading: heading.line)
    for index, release in enumerate(ordered_releases):
        end_line = ordered_releases[index + 1].line if index + 1 < len(ordered_releases) else len(lines) + 1
        nested = [
            heading
            for heading in headings
            if release.line < heading.line < end_line and heading.level > release.level
        ]
        bullets = [
            line_number
            for line_number in range(release.line + 1, end_line)
            if BULLET_RE.match(lines[line_number - 1])
        ]
        if not bullets:
            continue
        uses_categories = bool(nested)
        modes.add(uses_categories)
        for heading in nested:
            name = normalize_heading(heading.text)
            if name in CATEGORY_WORDS or not VERSION_RE.search(heading.text):
                category_names.append(heading.text.strip())
    if len(modes) > 1:
        return None, list(dict.fromkeys(category_names)), True
    if modes:
        return modes.pop(), list(dict.fromkeys(category_names)), False
    return None, [], False


def entry_prefix_style(entry: str) -> str:
    if re.match(r"^`[^`]+`\s*:", entry):
        return "backtick-colon"
    if re.match(r"^`[^`]+`", entry):
        return "backtick"
    token = re.match(r"^([^\s:]{1,40})\s*:", entry)
    if token and (not token.group(1).islower() or re.search(r"[\d._/-]", token.group(1))):
        return "colon"
    return "absent"


def strip_entry_prefix(entry: str) -> str:
    backtick = re.match(r"^`[^`]+`\s*:?[ \t]*(.*)$", entry)
    if backtick:
        return backtick.group(1)
    token = re.match(r"^([^\s:]{1,40})\s*:\s*(.*)$", entry)
    if token and (not token.group(1).islower() or re.search(r"[\d._/-]", token.group(1))):
        return token.group(2)
    return entry


def entry_grouping(grouped_categories: bool | None, entries: list[str]) -> str:
    if grouped_categories is True:
        return "category-headings"
    if not entries:
        return "unknown"
    inline_flags = [
        bool(re.match(r"^[^\s:]+\s+-\s+\S", strip_entry_prefix(entry))) for entry in entries
    ]
    if all(inline_flags):
        return "inline-verb"
    if any(inline_flags):
        return "mixed"
    return "plain"


def detect_language(entries: Iterable[str]) -> str:
    words = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", " ".join(entries).casefold())
    italian = sum(word in ITALIAN_WORDS for word in words)
    english = sum(word in ENGLISH_WORDS for word in words)
    if italian and english:
        if max(italian, english) < 2 * min(italian, english):
            return "mixed"
    if italian > english:
        return "it"
    if english > italian:
        return "en"
    return "unknown"


def analyze(path: Path) -> dict[str, object]:
    result: dict[str, object] = {
        "path": str(path.resolve()),
        "status": "detected",
        "heading_style": "unknown",
        "unreleased": {"present": False, "label": None},
        "grouped_categories": None,
        "categories": [],
        "entry_grouping": "unknown",
        "entry_prefix_style": "unknown",
        "language": "unknown",
        "release_order": "unknown",
        "compare_links": {"present": False, "style": "none"},
        "issues": [],
    }
    if not path.is_file():
        result["status"] = "missing"
        result["issues"] = ["changelog file does not exist"]
        return result
    content = path.read_text(encoding="utf-8-sig")
    if not content.strip():
        result["status"] = "empty"
        result["issues"] = ["changelog file is empty"]
        return result

    lines = content.splitlines()
    headings = collect_headings(lines)
    releases = [heading for heading in headings if is_release_heading(heading.text)]
    published = [heading for heading in releases if not is_unreleased(heading.text)]
    unreleased = next((heading for heading in releases if is_unreleased(heading.text)), None)
    styles = list(dict.fromkeys(release_heading_style(heading) for heading in published))
    issues: list[str] = []

    if not releases:
        issues.append("no release or unreleased heading could be identified")
    if len(styles) == 1:
        result["heading_style"] = styles[0]
    elif len(styles) > 1:
        result["heading_style"] = "mixed"
        issues.append(f"mixed release heading styles: {', '.join(styles)}")
    elif unreleased:
        result["heading_style"] = release_heading_style(unreleased)

    result["unreleased"] = {
        "present": unreleased is not None,
        "label": unreleased.text if unreleased else None,
    }
    grouped, names, mixed_category_usage = categories(headings, releases, lines)
    result["grouped_categories"] = grouped
    result["categories"] = names
    if mixed_category_usage:
        issues.append("some populated releases use category headings while others use direct entries")

    first_release_line = min((heading.line for heading in releases), default=len(lines) + 1)
    entries = [
        match.group(1)
        for line_number, line in enumerate(lines, start=1)
        if line_number > first_release_line and (match := BULLET_RE.match(line))
    ]
    result["entry_grouping"] = entry_grouping(grouped, entries)
    if result["entry_grouping"] == "mixed":
        issues.append("entries mix inline verbs with plain descriptions")
    prefix_styles = list(dict.fromkeys(entry_prefix_style(entry) for entry in entries))
    if len(prefix_styles) == 1:
        result["entry_prefix_style"] = prefix_styles[0]
    elif len(prefix_styles) > 1:
        result["entry_prefix_style"] = "mixed"
        issues.append(f"mixed entry prefix styles: {', '.join(prefix_styles)}")
    result["language"] = detect_language(entries)
    if result["language"] == "mixed":
        issues.append("entries appear to use mixed languages")

    result["release_order"] = release_order(published)
    if result["release_order"] == "inconsistent":
        issues.append("release dates are not in a consistent order")

    compare_lines = [line for line in lines if COMPARE_RE.search(line)]
    reference_compare = any(REFERENCE_LINK_RE.match(line) and COMPARE_RE.search(line) for line in compare_lines)
    if compare_lines:
        style = "reference" if reference_compare and len(compare_lines) == sum(
            bool(REFERENCE_LINK_RE.match(line)) for line in compare_lines
        ) else "mixed-or-inline"
        result["compare_links"] = {"present": True, "style": style}

    if issues:
        result["status"] = "ambiguous"
    result["issues"] = issues
    return result


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parse_args()
    issues: list[str] = []
    if args.changelog is not None:
        path = args.changelog
        if not path.is_absolute():
            path = args.project_root / path
    else:
        path, issues = find_changelog(args.project_root)
        if path is None:
            status = "ambiguous" if issues else "missing"
            report = {
                "path": None,
                "status": status,
                "heading_style": "unknown",
                "unreleased": {"present": False, "label": None},
                "grouped_categories": None,
                "categories": [],
                "entry_grouping": "unknown",
                "entry_prefix_style": "unknown",
                "language": "unknown",
                "release_order": "unknown",
                "compare_links": {"present": False, "style": "none"},
                "issues": issues or ["no changelog found"],
            }
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
            return 0

    print(json.dumps(analyze(path), ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
