#!/usr/bin/env python3

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
import sys

from issue_status import insert_register_row, read_document
from issue_templates import add_language_argument, render, select_language, severity
from document_contract import enum_choices, message


PROJECT_CODE_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$")
ISSUE_FILE_RE = re.compile(r"^ISS-([0-9]{4})\.md$")
ISSUE_CODE_RE = re.compile(r"\bISS-([0-9]{4})\b")

SEVERITIES = enum_choices("severity")


@dataclass(frozen=True)
class Issue:
    code: str
    title: str
    area: str
    severity: str
    origin: str
    reporter: str
    stories: tuple[str, ...]
    tasks: tuple[str, ...]
    tech_debts: tuple[str, ...]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize a project issue register or add a new ISS-NNNN issue."
    )
    parser.add_argument("project_code", help="Project code, for example APP-DEMO.")
    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root containing _docs. Default: current directory.",
    )
    parser.add_argument("--docs-root", help="Directory containing project docs folders, including nested layouts.")
    parser.add_argument("--author", default="JumpySpec", help="Author written in new document headers. Default: JumpySpec.")
    parser.add_argument(
        "--add", action="store_true", help="Allocate and create a new issue."
    )
    parser.add_argument("--title", help="Issue title; required with --add.")
    parser.add_argument("--area", help="Affected area; required with --add.")
    parser.add_argument(
        "--severity",
        choices=SEVERITIES,
        default=None,
        help="Initial severity key; defaults to unassessed.",
    )
    parser.add_argument("--origin", default="-", help="Origin of the observation.")
    parser.add_argument("--reporter", default="-", help="Reporter or evidence source.")
    parser.add_argument("--story", action="append", default=[], help="Linked story code; repeatable.")
    parser.add_argument("--task", action="append", default=[], help="Linked task code; repeatable.")
    parser.add_argument("--td", action="append", default=[], help="Related TD-NNNN; repeatable.")
    add_language_argument(parser)
    return parser.parse_args()


def today() -> str:
    return datetime.now().astimezone().date().isoformat()


def clean(value: str) -> str:
    return " ".join(value.strip().split())


def markdown_cell(value: str) -> str:
    return clean(value).replace("|", "\\|") or "-"


def joined(values: tuple[str, ...]) -> str:
    return ", ".join(values) if values else "-"


def linked_items(issue: Issue) -> str:
    items = [f"`{value}`" for value in (*issue.stories, *issue.tasks)]
    items.extend(
        f"[{value}](../_tech_debt/{value}.md)" for value in issue.tech_debts
    )
    return ", ".join(items) if items else "-"


def build_register(project_code: str, author: str, language: str = "en") -> str:
    return render("register", language=language, project_code=project_code, author=author, date=today())


def build_detail(issue: Issue, project_code: str, author: str, language: str = "en") -> str:
    td_links = ", ".join(f"[{value}](../_tech_debt/{value}.md)" for value in issue.tech_debts) if issue.tech_debts else "-"
    return render("detail", language=language, code=issue.code, title=issue.title, project_code=project_code,
                  author=author, date=today(), origin=issue.origin, severity=issue.severity,
                  area=issue.area, reporter=issue.reporter, stories=joined(issue.stories),
                  tasks=joined(issue.tasks), td_links=td_links)


def register_row(issue: Issue) -> str:
    return (
        f"| `[ ]` | [{issue.code}]({issue.code}.md) | {markdown_cell(issue.title)} | "
        f"{markdown_cell(issue.area)} | {issue.severity} | {markdown_cell(issue.origin)} | "
        f"{linked_items(issue)} | {message('issue.pending')} |"
    )


def scan_ids(issues_dir: Path) -> set[int]:
    ids: set[int] = set()
    for location in (issues_dir, issues_dir.parent / "_archive" / "issues"):
        if not location.exists():
            continue
        for child in location.iterdir():
            match = ISSUE_FILE_RE.fullmatch(child.name)
            if match:
                ids.add(int(match.group(1)))

    register = issues_dir / "00_issues.md"
    if register.exists():
        for match in ISSUE_CODE_RE.finditer(register.read_text(encoding="utf-8")):
            ids.add(int(match.group(1)))
    return ids


def next_code(issues_dir: Path) -> str:
    ids = scan_ids(issues_dir)
    value = max(ids, default=0) + 1
    if value > 9999:
        raise ValueError("ISS-NNNN namespace exhausted")
    return f"ISS-{value:04d}"


def ensure_register(issues_dir: Path, project_code: str, author: str, language: str = "en") -> Path:
    register = issues_dir / "00_issues.md"
    if register.exists():
        print(f"skip  {register}")
    else:
        register.write_text(build_register(project_code, author, language), encoding="utf-8", newline="\n")
        print(f"write {register}")
    return register


def append_row(register: Path, issue: Issue, language: str = "en") -> None:
    content = read_document(register)
    updated = insert_register_row(content, register_row(issue), issue.code)
    with register.open("w", encoding="utf-8", newline="") as stream:
        stream.write(updated)


def validate_code_list(values: list[str], pattern: str, label: str) -> tuple[str, ...]:
    regex = re.compile(pattern)
    normalized = tuple(dict.fromkeys(clean(value) for value in values))
    invalid = [value for value in normalized if not regex.fullmatch(value)]
    if invalid:
        raise ValueError(f"invalid {label}: {', '.join(invalid)}")
    return normalized


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parse_args()
    if not PROJECT_CODE_RE.fullmatch(args.project_code):
        print("error: invalid project code", file=sys.stderr)
        return 1

    project_root = Path(args.project_root).resolve()
    docs_root = Path(args.docs_root).resolve() if args.docs_root else project_root / "_docs"
    project_docs = docs_root / args.project_code
    if not project_docs.is_dir():
        print(f"error: project docs directory not found: {project_docs}", file=sys.stderr)
        return 1

    issues_dir = project_docs / "_issues"
    try:
        register_path = issues_dir / "00_issues.md"
        texts = [read_document(register_path)] if register_path.exists() else []
        language = select_language(args.language, texts, project_docs)
        selected_severity = severity(args.severity, default="unassessed")
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    issues_dir.mkdir(parents=True, exist_ok=True)
    register = ensure_register(issues_dir, args.project_code, clean(args.author), language)
    if not args.add:
        return 0

    if not args.title or not clean(args.title) or not args.area or not clean(args.area):
        print("error: --add requires non-empty --title and --area", file=sys.stderr)
        return 1

    try:
        stories = validate_code_list(
            args.story,
            rf"{re.escape(args.project_code)}-[0-9]{{3,4}}",
            "story code",
        )
        tasks = validate_code_list(
            args.task, r"(?:F[0-9]{2}T[0-9]{2}|TS-[0-9]+)", "task code"
        )
        tech_debts = validate_code_list(args.td, r"TD-[0-9]{4}", "TD code")
        code = next_code(issues_dir)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    issue = Issue(
        code=code,
        title=clean(args.title),
        area=clean(args.area),
        severity=selected_severity,
        origin=clean(args.origin) or "-",
        reporter=clean(args.reporter) or "-",
        stories=stories,
        tasks=tasks,
        tech_debts=tech_debts,
    )
    detail = issues_dir / f"{code}.md"
    try:
        with detail.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(build_detail(issue, args.project_code, clean(args.author), language))
        print(f"write {detail}")
        append_row(register, issue, language)
        print(f"row   {code} -> {register}")
    except FileExistsError:
        print(f"error: issue detail already exists: {detail}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        if detail.exists():
            detail.unlink()
        print(f"error: unable to add issue: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
