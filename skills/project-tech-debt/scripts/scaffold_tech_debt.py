#!/usr/bin/env python3

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
import sys

from debt_templates import add_language_argument, catalog, detect_language, render, select_language, severity
from document_contract import (before_table, contract, enum_choices, enum_labels, label, marker, message,
                               require_schema, section, table_indices)


PROJECT_CODE_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$")
TD_CODE_RE = re.compile(r"^TD-([0-9]{4})$")
TD_FILE_RE = re.compile(r"^TD-([0-9]{4})\.md$")
DEBT_STATE_RE = "(?:" + "|".join(re.escape(state) for state in contract()["enums"]["debt.state"]) + ")"
TD_ROW_RE = re.compile(rf"^\|\s*`?{DEBT_STATE_RE}`?\s*\|\s*TD-([0-9]{{4}})\s*\|")
SEVERITIES = enum_choices("severity", {"high", "medium", "low"})


@dataclass(frozen=True)
class TechDebt:
    code: str
    area: str
    description: str
    severity: str
    story: str
    title: str
    status: str = "[ ]"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create or update the _tech_debt register for a project and add tech debt items.",
    )
    parser.add_argument(
        "project_code",
        help="Project code, for example APP-DEMO.",
    )
    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root where the _docs directory exists. Default: current directory.",
    )
    parser.add_argument("--docs-root", help="Directory containing project docs folders, including nested layouts.")
    parser.add_argument(
        "--author",
        default="Claude",
        help="Author value to write in file headers. Default: Claude.",
    )
    parser.add_argument(
        "--add",
        action="store_true",
        help="Add a new tech debt item (allocates the next TD-NNNN id).",
    )
    parser.add_argument(
        "--area",
        help="Area / file impacted by the debt (used in the register and detail file).",
    )
    parser.add_argument(
        "--evergreen",
        action="store_true",
        help="Create an always-open debt with status [e]. Requires --add.",
    )
    parser.add_argument(
        "--description",
        help="Short description for the register row.",
    )
    parser.add_argument(
        "--severity",
        choices=SEVERITIES,
        default=None,
        help="Severity key; defaults to medium.",
    )
    parser.add_argument(
        "--title",
        help="Title for the detail file. Default: derived from --description.",
    )
    parser.add_argument(
        "--story",
        default="-",
        help="Linked story code, if already promoted. Default: -.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite the detail file if it already exists.",
    )
    add_language_argument(parser)
    return parser.parse_args()


def project_name_label(project_code: str) -> str:
    return project_code


def build_register_header(project_code: str, author: str, language: str = "en") -> str:
    return render("register", language=language, project_code=project_code, author=author,
                  date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


def build_detail_body(debt: TechDebt) -> str:
    labels = enum_labels("debt.state")
    body = catalog()["detail"].split("-->\n", 1)[1]
    return body.format_map(dict(code=debt.code, title=debt.title, area=wrap_area(debt.area),
        severity=debt.severity, status=debt.status, status_label=labels[debt.status], story=debt.story))


def build_detail_header(debt: TechDebt, author: str, language: str = "en") -> str:
    header = catalog()["detail"].split("-->\n", 1)[0] + "-->\n"
    return header.format_map(dict(code=debt.code, title=debt.title, author=author, language=language,
                                 date=datetime.now().strftime("%Y-%m-%d %H:%M:%S")))


def wrap_area(area: str) -> str:
    area = area.strip()
    if not area or area == "-":
        return "-"
    if area.startswith("`") and area.endswith("`"):
        return area
    return f"`{area}`"


def build_register_row(debt: TechDebt) -> str:
    return (
        f"| {debt.status} | {debt.code} | {wrap_area(debt.area)} | {debt.description} | "
        f"{debt.severity} | {debt.story} | [{debt.code}]({debt.code}.md) |"
    )


def scan_existing_ids(tech_debt_dir: Path) -> set[int]:
    ids: set[int] = set()

    locations = (tech_debt_dir, tech_debt_dir.parent / "_archive" / "tech_debt")
    for location in locations:
        if not location.exists():
            continue
        for child in location.iterdir():
            file_match = TD_FILE_RE.match(child.name)
            if file_match:
                ids.add(int(file_match.group(1)))

    register_path = tech_debt_dir / "00_tech_debt.md"
    if register_path.exists():
        for line in register_path.read_text(encoding="utf-8").splitlines():
            row_match = TD_ROW_RE.match(line.strip())
            if row_match:
                ids.add(int(row_match.group(1)))

    return ids


def next_td_code(tech_debt_dir: Path) -> str:
    ids = scan_existing_ids(tech_debt_dir)
    next_id = (max(ids) + 1) if ids else 1
    return f"TD-{next_id:04d}"


def ensure_register(tech_debt_dir: Path, project_code: str, author: str, language: str = "en") -> Path:
    register_path = tech_debt_dir / "00_tech_debt.md"
    if not register_path.exists():
        register_path.write_text(
            build_register_header(project_code, author, language), encoding="utf-8", newline="\n"
        )
        print(f"write {register_path}")
    else:
        print(f"skip  {register_path}")
    return register_path


def add_evergreen_status_to_legend(prefix: str) -> str:
    found = section(prefix, "document.status_convention")
    heading = label("sections", "document.status_convention")
    legend_entry = "- [e] " + message("debt.evergreen")
    if not found:
        addition = marker("section", "document.status_convention") + "\n## " + heading + "\n\n" + legend_entry + "\n\n"
        return before_table(prefix, addition, "debt.register")

    status_list = re.search(
        rf"(?m)^- {DEBT_STATE_RE}[^\n]*(?:\n- {DEBT_STATE_RE}[^\n]*)*", found.group("body")
    )
    if status_list:
        if re.search(r"(?m)^- \[e\][ \t]+", status_list.group()):
            return prefix
        index = found.start("body") + status_list.end()
        return prefix[:index] + "\n" + legend_entry + prefix[index:]

    index = found.start("body")
    return prefix[:index] + "\n" + legend_entry + "\n\n" + prefix[index:]


def insert_register_row(text: str, debt: TechDebt) -> str:
    try:
        require_schema(text)
    except ValueError as error:
        raise ValueError(f"{error}; register left unchanged") from None
    lines = text.splitlines(keepends=True)
    candidates = table_indices(text, "debt.register")
    if not candidates:
        raise ValueError("register table header not found; register left unchanged")
    start = candidates[0]

    if start + 1 >= len(lines) or not re.fullmatch(
        r"\|(?:[ \t]*:?-+:?[ \t]*\|){7}", lines[start + 1].strip()
    ):
        raise ValueError("invalid register table separator; register left unchanged")

    end = start + 2
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1

    prefix = "".join(lines[:start])
    if debt.status == "[e]":
        prefix = add_evergreen_status_to_legend(prefix)
    prefix += "".join(lines[start:end])
    if not prefix.endswith("\n"):
        prefix += "\n"
    return prefix + build_register_row(debt) + "\n" + "".join(lines[end:])


def add_tech_debt(
    tech_debt_dir: Path,
    project_code: str,
    author: str,
    area: str,
    description: str,
    severity: str,
    title: str | None,
    story: str,
    force: bool,
    evergreen: bool = False,
    language: str = "en",
) -> int:
    register_path = ensure_register(tech_debt_dir, project_code, author, language)

    code = next_td_code(tech_debt_dir)
    final_title = (title or description).strip()
    debt = TechDebt(
        code=code,
        area=area.strip(),
        description=description.strip(),
        severity=severity,
        story=story.strip() or "-",
        title=final_title,
        status="[e]" if evergreen else "[ ]",
    )

    detail_path = tech_debt_dir / f"{code}.md"
    if detail_path.exists() and not force:
        print(f"error: detail file already exists: {detail_path}", file=sys.stderr)
        return 1

    try:
        updated_register = insert_register_row(register_path.read_text(encoding="utf-8"), debt)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    detail_path.write_text(
        build_detail_header(debt, author, language) + build_detail_body(debt),
        encoding="utf-8",
        newline="\n",
    )
    print(f"write {detail_path}")

    register_path.write_text(updated_register, encoding="utf-8", newline="\n")
    print(f"row   {code} -> {register_path}")
    return 0


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parse_args()

    if args.evergreen and not args.add:
        print("error: --evergreen requires --add", file=sys.stderr)
        return 1

    if not PROJECT_CODE_RE.match(args.project_code):
        print(
            "error: invalid project code. Expected uppercase letters/digits with optional hyphen-separated segments.",
            file=sys.stderr,
        )
        return 1

    project_root = Path(args.project_root).resolve()
    docs_root = Path(args.docs_root).resolve() if args.docs_root else project_root / "_docs"
    project_docs_dir = docs_root / args.project_code
    if not project_docs_dir.exists():
        print(
            f"error: project docs directory not found: {project_docs_dir}",
            file=sys.stderr,
        )
        return 1

    tech_debt_dir = project_docs_dir / "_tech_debt"
    try:
        register = tech_debt_dir / "00_tech_debt.md"
        texts = [register.read_text(encoding="utf-8")] if register.exists() else []
        language = select_language(args.language, texts, project_docs_dir)
        selected_severity = severity(args.severity)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    tech_debt_dir.mkdir(parents=True, exist_ok=True)
    print(f"docs  {tech_debt_dir}")

    if args.add:
        if not args.area or not args.description:
            print(
                "error: --add requires --area and --description.",
                file=sys.stderr,
            )
            return 1
        return add_tech_debt(
            tech_debt_dir=tech_debt_dir,
            project_code=args.project_code,
            author=args.author,
            area=args.area,
            description=args.description,
            severity=selected_severity,
            title=args.title,
            story=args.story,
            force=args.force,
            evergreen=args.evergreen,
            language=language,
        )

    ensure_register(tech_debt_dir, args.project_code, args.author, language)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
