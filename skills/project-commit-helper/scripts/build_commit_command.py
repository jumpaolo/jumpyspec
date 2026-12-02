#!/usr/bin/env python3

from __future__ import annotations

import argparse
from dataclasses import dataclass
import shlex
import re
import sys


STORY_RE = re.compile(r"^(?!(?:TD|ISS)-[0-9]{4}(?![\w-]))[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-[0-9]{3,4}$")
GENERIC_STORY_CODE = "[*]"
TASK_RE = re.compile(r"^F[0-9]{2}T[0-9]{2}$")
TECHNICAL_SCOPES = ("FE", "BE", "INFRA", "SCRIPT", "DB", "CI", "TEST", "DOCS")
MULTI_SCOPE = "*"


@dataclass(frozen=True)
class CommitEntry:
    scope: str | None
    tasks: tuple[str, ...]
    description: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a git add && git commit command for a project story or generic activity."
    )
    parser.add_argument(
        "--story-code",
        required=True,
        help="Story code, e.g. PRJ-DV-001, or [*] for a generic activity",
    )
    parser.add_argument(
        "--scope",
        required=True,
        help="Technical scope: FE, BE, INFRA, SCRIPT, DB, CI, TEST, DOCS, or *",
    )
    parser.add_argument("--title", required=True, help="Commit title without story code prefix")
    parser.add_argument(
        "--file",
        action="append",
        default=[],
        dest="files",
        help="File to include in git add. Repeatable.",
    )
    parser.add_argument(
        "--entry",
        action="append",
        default=[],
        help=(
            "Commit entry. Format: 'description' or "
            "'F01T01,F01T02:description'. With --scope '*', prefix every entry "
            "with its scope and '|', e.g. 'BE|F01T01:description'. Repeatable."
        ),
    )
    return parser.parse_args()


def parse_entry(raw: str) -> CommitEntry:
    clean_raw = raw.strip()
    entry_scope = None
    if "|" in clean_raw:
        raw_scope, clean_raw = clean_raw.split("|", 1)
        entry_scope = raw_scope.strip()
        if entry_scope not in TECHNICAL_SCOPES:
            expected = ", ".join(TECHNICAL_SCOPES)
            raise ValueError(
                f"Invalid entry scope '{entry_scope}'. Expected one of: {expected}."
            )

    if ":" not in clean_raw:
        description = clean_raw.strip()
        if not description:
            raise ValueError("Empty generic commit description.")
        return CommitEntry(scope=entry_scope, tasks=(), description=description)

    raw_tasks, raw_description = clean_raw.split(":", 1)
    description = raw_description.strip()
    if not description:
        raise ValueError(f"Missing description in entry: {raw}")

    tasks = tuple(task.strip() for task in raw_tasks.split(",") if task.strip())
    if not tasks:
        raise ValueError(f"Missing task list before ':' in entry: {raw}")

    invalid = [task for task in tasks if not TASK_RE.match(task)]
    if invalid:
        raise ValueError(f"Invalid task codes in entry '{raw}': {', '.join(invalid)}")

    return CommitEntry(scope=entry_scope, tasks=tasks, description=description)


def build_subject(story_code: str, scope: str, title: str) -> str:
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Commit title cannot be empty.")
    return f"{story_code} - [@{scope}] {clean_title}"


def build_message(entry: CommitEntry) -> str:
    scope_label = f"[@{entry.scope}]" if entry.scope else ""
    if not entry.tasks:
        return f"- {scope_label}[#] {entry.description}"

    task_label = ", ".join(f"#{task}" for task in entry.tasks)
    return f"- {scope_label}[{task_label}] {entry.description}"


def shell_join(parts: list[str]) -> str:
    return " ".join(shlex.quote(part) for part in parts)


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parse_args()

    if args.story_code != GENERIC_STORY_CODE and not STORY_RE.match(args.story_code):
        print(
            "error: invalid story code. Expected format PRJ-DV-001 or [*].",
            file=sys.stderr,
        )
        return 1

    if args.scope != MULTI_SCOPE and args.scope not in TECHNICAL_SCOPES:
        expected = ", ".join((*TECHNICAL_SCOPES, MULTI_SCOPE))
        print(
            f"error: invalid technical scope. Expected one of: {expected}.",
            file=sys.stderr,
        )
        return 1

    if not args.files:
        print("error: provide at least one --file.", file=sys.stderr)
        return 1

    if not args.entry:
        print("error: provide at least one --entry.", file=sys.stderr)
        return 1

    try:
        subject = build_subject(args.story_code, args.scope, args.title)
        entries = [parse_entry(entry) for entry in args.entry]
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    has_task_entries = any(entry.tasks for entry in entries)
    if args.story_code == GENERIC_STORY_CODE and has_task_entries:
        print(
            "error: [*] is allowed only when every commit entry is generic.",
            file=sys.stderr,
        )
        return 1

    entry_scopes = {entry.scope for entry in entries if entry.scope}
    if args.scope == MULTI_SCOPE:
        if any(entry.scope is None for entry in entries):
            print(
                "error: every entry must declare its technical scope when --scope '*' is used.",
                file=sys.stderr,
            )
            return 1
        if len(entry_scopes) < 2:
            print(
                "error: --scope '*' requires at least two distinct entry scopes.",
                file=sys.stderr,
            )
            return 1
    elif entry_scopes:
        print(
            "error: entry scopes are allowed only when --scope '*' is used.",
            file=sys.stderr,
        )
        return 1
    if args.story_code != GENERIC_STORY_CODE and not has_task_entries:
        print(
            "error: use [*] when every commit entry is generic.",
            file=sys.stderr,
        )
        return 1

    add_cmd = shell_join(["git", "add", "--", *args.files])
    commit_parts = ["git", "commit", "-m", subject]
    for entry in entries:
        commit_parts.extend(["-m", build_message(entry)])
    commit_cmd = shell_join(commit_parts)

    print(f"{add_cmd} && {commit_cmd}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
