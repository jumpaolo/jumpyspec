#!/usr/bin/env python3

from __future__ import annotations

import argparse
from collections.abc import Collection
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
import sys

from planning_templates import add_language_argument, detect_language, render, select_language
from document_contract import (before_table, contract, enum_labels, label, marker, mask_code, message, metadata,
                               require_schema, row_cells, section, table_indices, tasks, title_length_warning)


PROJECT_CODE_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$")
# TD-NNNN and ISS-NNNN are debt and issue codes, never story codes.
STORY_CODE_PATTERN = r"(?!(?:TD|ISS)-[0-9]{4}(?![\w-]))[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-[0-9]{3,4}"
STORY_DIR_RE = re.compile(rf"^{STORY_CODE_PATTERN}$")
LOCAL_DEPENDENCY_RE = re.compile(r"F[0-9]{2}(?:T[0-9]{2})?")
EXTERNAL_DEPENDENCY_RE = re.compile(rf"{STORY_CODE_PATTERN}(?:\.{LOCAL_DEPENDENCY_RE.pattern})?")
STORY_STATE_RE = "(?:" + "|".join(re.escape(state) for state in contract()["enums"]["story.state"]) + ")"
STORY_ROW_RE = re.compile(
    rf"^\|[ \t]*(?P<status>{STORY_STATE_RE})[ \t]*\|[ \t]*(?P<story>{STORY_CODE_PATTERN})[ \t]*\|"
)
TASK_STATES = tuple(contract()["enums"]["task.state"])
# A story is complete when every task is done, moved or cancelled, and started once any task left "[ ]".
RESOLVED_TASK_STATUSES = {"[x]", "[>]", "[-]"}
ACTIVE_TASK_STATUSES = set(TASK_STATES) - {"[ ]"}


@dataclass(frozen=True)
class PlanningStory:
    status: str
    story: str
    short_description: str
    depends_on: str
    # Where the short description comes from: the overview title, or the objective when the title is missing.
    source: str = "title"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create or update _docs/<project-code>/planning.md."
    )
    parser.add_argument(
        "project_code",
        help="Project code, for example APP or APP-BE.",
    )
    parser.add_argument(
        "--project-root",
        default=".",
        help=(
            "Project root where the _docs directory exists. Default: current directory. "
            "For compatibility, this may also point to a docs root that directly contains project folders."
        ),
    )
    parser.add_argument(
        "--docs-root",
        help=(
            "Directory that directly contains project docs folders. "
            "Use this for nested layouts such as _docs/AREA/<project-code>."
        ),
    )
    parser.add_argument(
        "--author",
        default="JumpySpec",
        help="Author used when creating planning.md. Default: JumpySpec.",
    )
    parser.add_argument("--updated-by", help="Real identity updating an existing execution plan, when changed.")
    parser.add_argument("--execution-proposal", type=Path, help="Complete ordered JSON proposal for an existing execution plan; never creates a plan implicitly.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview planning and existing execution plan without writing.")
    mode.add_argument("--check", action="store_true", help="Validate synchronization without writing; exit 1 if changes are needed.")
    add_language_argument(parser)
    return parser.parse_args()


def resolve_project_docs_dir(project_code: str, project_root: str, docs_root: str | None) -> Path:
    if docs_root:
        return Path(docs_root).resolve() / project_code

    root = Path(project_root).resolve()
    default_project_docs_dir = root / "_docs" / project_code
    if default_project_docs_dir.exists():
        return default_project_docs_dir

    docs_root_project_dir = root / project_code
    if docs_root_project_dir.exists():
        return docs_root_project_dir

    if root.name == project_code:
        return root

    return default_project_docs_dir


def story_state_labels() -> dict[str, str]:
    """Legend entries for the story states of the document contract, in English like every state label."""
    labels = enum_labels("story.state")
    return {key: message("story.evergreen") if key == "[e]" else value for key, value in labels.items()}


def build_planning_header(author: str, language: str = "en") -> str:
    legend = "\n".join(f"- {key} {value}" for key, value in story_state_labels().items())
    return render("register", language=language, author=author, date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                  story_states=legend)


def extract_task_statuses(tasklist_text: str) -> list[str]:
    """States of the tasks in the marked task tables; raises ValueError on an invalid structure."""
    return [task["state"] for task in tasks(tasklist_text)]


def aggregate_story_status_from_text(tasklist_text: str) -> str:
    statuses = extract_task_statuses(tasklist_text)
    if not statuses:
        return "[ ]"
    if all(status in RESOLVED_TASK_STATUSES for status in statuses):
        return "[x]"
    if any(status in ACTIVE_TASK_STATUSES for status in statuses):
        return "[~]"
    return "[ ]"


def aggregate_story_status(story_dir: Path) -> str:
    """Aggregate state of a story; raises ValueError when its tasklist cannot be read."""
    tasklist_path = story_dir / "02_tasklist.md"
    if not tasklist_path.exists():
        return "[ ]"
    try:
        return aggregate_story_status_from_text(tasklist_path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"invalid tasklist structure ({error})") from None


def extract_short_description(story_dir: Path) -> tuple[str, str]:
    """The short description and its source: "title", "objective", or "undefined"."""
    overview_path = story_dir / "00_overview.md"
    if not overview_path.exists():
        return message("undefined"), "undefined"

    content = overview_path.read_text(encoding="utf-8")
    # The story title is the short description; a placeholder title falls back to the objective.
    title = metadata(content, "story.title")
    placeholders = {message("undefined").rstrip(".")}
    if title and title.rstrip(".") not in placeholders:
        return title, "title"
    objective = section(content, "story.objective")
    if objective is None:
        raise ValueError("Missing semantic section: story.objective")
    if objective:
        for line in mask_code(objective.group("body")).splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith(("- ", "<!--")):
                return stripped, "objective"
    return message("undefined"), "undefined"


def extract_depends_on(story_dir: Path, *, warn_invalid: bool = True) -> str:
    tasklist_path = story_dir / "02_tasklist.md"
    if not tasklist_path.exists():
        return "-"
    found = tasks(tasklist_path.read_text(encoding="utf-8"))

    dependencies: dict[str, None] = {}
    for task in found:
        value = task["dependencies"]
        if value == "-":
            continue
        if value.startswith("[") and value.endswith("]"):
            value = value[1:-1]
        invalid = []
        for item in value.split(","):
            reference = item.strip()
            if EXTERNAL_DEPENDENCY_RE.fullmatch(reference):
                dependencies[reference] = None
            elif warn_invalid and not LOCAL_DEPENDENCY_RE.fullmatch(reference):
                invalid.append(repr(reference))
        if invalid:
            print(
                f"warning: {tasklist_path}: task {task['code']}: "
                f"invalid Depends On items: {', '.join(invalid)}",
                file=sys.stderr,
            )

    return ", ".join(dependencies) if dependencies else "-"


def collect_project_stories(
    project_docs_dir: Path, existing_story_codes: Collection[str] = (),
) -> list[PlanningStory]:
    stories: dict[str, PlanningStory] = {}
    locations = (
        (project_docs_dir, False),
        (project_docs_dir / "_archive" / "stories", True),
    )
    for location, archived in locations:
        if not location.exists():
            continue
        for story_dir in sorted(location.iterdir()):
            if not story_dir.is_dir() or not STORY_DIR_RE.match(story_dir.name):
                continue
            if story_dir.name in stories:
                raise ValueError(f"story exists in both active docs and archive: {story_dir.name}")
            try:
                short_description, source = extract_short_description(story_dir)
                stories[story_dir.name] = PlanningStory(
                    status="[a]" if archived else aggregate_story_status(story_dir),
                    story=story_dir.name,
                    short_description=short_description,
                    depends_on=extract_depends_on(story_dir, warn_invalid=story_dir.name not in existing_story_codes),
                    source=source,
                )
            except ValueError as error:
                # Unreadable documents leave the story as it is: an existing row keeps its state.
                print(f"warning: {story_dir.name}: {error}; existing row preserved", file=sys.stderr)
                stories[story_dir.name] = PlanningStory(
                    status="[a]" if archived else None, story=story_dir.name,
                    short_description=message("undefined"), depends_on="-")
    return [stories[code] for code in sorted(stories)]


def build_story_row(story: PlanningStory) -> str:
    return (
        f"| {story.status or '[ ]'} | {story.story} | "
        f"{story.short_description} | {story.depends_on} |"
    )


def warn_about_short_descriptions(rows: dict[str, str], new: list[PlanningStory]) -> None:
    """Warnings only: the rows are written as they are, so old projects can be tidied when convenient."""
    for story in new:
        if story.source == "objective":
            print(f"warning: {story.story}: the overview has no title; the short description is taken from "
                  "the objective. Add a `title:` line to the overview header", file=sys.stderr)
    for code, row in rows.items():
        cells = row_cells(row)
        if cells and len(cells) > 2 and (too_long := title_length_warning(cells[2])):
            print(f"warning: {code}: short description is {too_long}; propose a shorter title to the "
                  "product owner", file=sys.stderr)


def parse_existing_story_rows(table_text: str) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in table_text.splitlines()[2:]:
        match = STORY_ROW_RE.match(line)
        if not match:
            raise ValueError(f"unrecognized planning row; planning left unchanged: {line}")
        code = match.group("story")
        if code in rows:
            raise ValueError(f"duplicate planning row; planning left unchanged: {code}")
        rows[code] = line
    return rows


def split_existing_planning(text: str) -> tuple[str, str, str]:
    lines = text.splitlines(keepends=True)
    try:
        candidates = table_indices(text, "story.register")
    except ValueError as error:
        raise ValueError(f"{error}; planning left unchanged") from None
    if not candidates:
        raise ValueError("planning table header not found; planning left unchanged")
    start = candidates[0]

    if start + 1 >= len(lines) or not re.fullmatch(
        r"\|(?:[ \t]*:?-+:?[ \t]*\|){4}", lines[start + 1].strip()
    ):
        raise ValueError("invalid planning table separator; planning left unchanged")

    end = start + 2
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1
    return "".join(lines[:start]), "".join(lines[start:end]), "".join(lines[end:])


def add_planning_statuses_to_legend(prefix: str) -> str:
    labels = story_state_labels()
    statuses = tuple((key, labels[key]) for key in ("[a]", "[e]", "[r]", "[s]"))
    heading = label("sections", "document.status_convention")
    found = section(prefix, "document.status_convention")
    if not found:
        legend = "\n".join(f"- {marker} {label}" for marker, label in statuses)
        addition = marker("section", "document.status_convention") + "\n## " + heading + "\n\n" + legend + "\n\n"
        return before_table(prefix, addition, "story.register")

    state = "(?:" + "|".join(re.escape(key) for key in labels) + ")"
    status_list = re.search(rf"(?m)^- {state}[^\n]*(?:\n- {state}[^\n]*)*", found.group("body"))
    existing_list = status_list.group() if status_list else ""
    missing = [
        f"- {marker} {label}"
        for marker, label in statuses
        if not re.search(rf"(?m)^- {re.escape(marker)}[ \t]+", existing_list)
    ]
    if not missing:
        return prefix
    additions = "\n".join(missing)
    if status_list:
        index = found.start("body") + status_list.end()
        return prefix[:index] + "\n" + additions + prefix[index:]

    index = found.start("body")
    return prefix[:index] + "\n" + additions + "\n\n" + prefix[index:]


def render_project_planning(project_docs_dir: Path, author: str, language: str | None = None) -> str:
    planning_path = project_docs_dir / "planning.md"
    texts = [planning_path.read_text(encoding="utf-8")] if planning_path.exists() else []
    for text in texts:
        try:
            require_schema(text)
        except ValueError as error:
            raise ValueError(f"{error}; planning left unchanged") from None
    language = select_language(language, texts, project_docs_dir)
    suffix = ""

    if texts:
        prefix, table, suffix = split_existing_planning(texts[0])
        existing_rows = parse_existing_story_rows(table)
        collected = collect_project_stories(project_docs_dir, existing_rows)
        rows = existing_rows.copy()
        added: list[PlanningStory] = []
        collected_codes = {story.story for story in collected}
        for code in sorted(existing_rows.keys() - collected_codes):
            print(
                f"warning: {code} has no active or archived story folder; existing row preserved",
                file=sys.stderr,
            )
        for story in collected:
            existing = existing_rows.get(story.story)
            if existing is None:
                rows[story.story] = build_story_row(story)
                added.append(story)
            else:
                match = STORY_ROW_RE.match(existing)
                start, end = match.span("status")
                status = story.status or match.group("status")
                if match.group("status") == "[e]":
                    if status == "[a]":
                        raise ValueError(
                            f"evergreen story is in archive; planning left unchanged: {story.story}"
                        )
                    status = "[e]"
                elif match.group("status") == "[r]":
                    if status == "[a]":
                        raise ValueError(
                            f"reopened story is in archive; planning left unchanged: {story.story}"
                        )
                    status = "[r]"
                elif match.group("status") == "[s]":
                    if status == "[a]":
                        raise ValueError(
                            f"suspended story is in archive; planning left unchanged: {story.story}"
                        )
                    status = "[s]"
                rows[story.story] = existing[:start] + status + existing[end:]
        body = add_planning_statuses_to_legend(prefix) + "".join(table.splitlines(keepends=True)[:2])
    else:
        collected = collect_project_stories(project_docs_dir)
        rows = {story.story: build_story_row(story) for story in collected}
        added = collected
        body = build_planning_header(author, language)
    warn_about_short_descriptions(rows, added)

    if not body.endswith("\n"):
        body += "\n"
    body += "".join(rows[code] + "\n" for code in sorted(rows))
    body += suffix
    return body


def prepare_project_updates(project_docs_dir: Path, project_code: str, author: str,
                            updated_by: str | None = None, proposal: list[dict] | None = None, language: str | None = None) -> tuple[dict, list[str]]:
    from manage_execution_plan import build_plan, ensure_backlink

    planning_path = project_docs_dir / "planning.md"
    original = planning_path.read_text(encoding="utf-8") if planning_path.exists() else None
    candidate = render_project_planning(project_docs_dir, author, language)
    changes, warnings = {}, []
    plan_path = project_docs_dir / "execution_plan.md"
    if plan_path.exists():
        old_plan = plan_path.read_text(encoding="utf-8")
        new_plan, warnings = build_plan(project_docs_dir, project_code, candidate, old_plan, author, updated_by, proposal, language=language)
        candidate = ensure_backlink(candidate)
        changes[plan_path] = (old_plan, new_plan)
    elif proposal is not None:
        raise ValueError("No execution plan exists; registry synchronization does not create one. Use manage_execution_plan.py --mode create")
    changes[planning_path] = (original, candidate)
    return changes, warnings


def sync_project_planning(project_docs_dir: Path, author: str, updated_by: str | None = None) -> Path:
    """Sync the registry and an optional plan, including callers of the Python helper."""
    from manage_execution_plan import apply_changes

    changes, warnings = prepare_project_updates(project_docs_dir, project_docs_dir.name, author, updated_by)
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    apply_changes(changes)
    planning_path = project_docs_dir / "planning.md"
    return planning_path


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parse_args()
    if not PROJECT_CODE_RE.match(args.project_code):
        print(
            "error: invalid project code. Expected uppercase letters/digits with optional hyphen-separated segments.",
            file=sys.stderr,
        )
        return 1

    project_docs_dir = resolve_project_docs_dir(
        project_code=args.project_code,
        project_root=args.project_root,
        docs_root=args.docs_root,
    )
    if not project_docs_dir.exists():
        print(f"error: project docs directory not found: {project_docs_dir}", file=sys.stderr)
        return 1

    try:
        from manage_execution_plan import apply_changes

        planning_path = project_docs_dir / "planning.md"
        proposal = json.loads(args.execution_proposal.read_text(encoding="utf-8")) if args.execution_proposal else None
        if proposal is not None and not isinstance(proposal, list):
            raise ValueError("The proposal must be a JSON array")
        changes, warnings = prepare_project_updates(
            project_docs_dir=project_docs_dir,
            project_code=args.project_code,
            author=args.author,
            updated_by=args.updated_by,
            proposal=proposal,
            language=args.language,
        )
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
        changed = apply_changes(changes, dry_run=args.dry_run, check=args.check)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"{'changes required' if changed and args.check else 'preview' if args.dry_run else 'updated' if changed else 'unchanged'} {planning_path}")
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
